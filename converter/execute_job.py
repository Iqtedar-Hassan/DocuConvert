from __future__ import annotations

import json
import logging
import re
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from converter.conversions import convert
from converter.worker import STORAGE, connect, contained_path


LOGGER = logging.getLogger("docuconvert.conversion")


def execute(job_id: str) -> int:
    connection = connect()
    work_dir = STORAGE / "work" / job_id
    output_dir = STORAGE / "converted" / job_id
    try:
        job = connection.execute(
            "SELECT j.id, j.target_format, j.settings_json, j.status, "
            "f.storage_path, f.original_name, f.source_format "
            "FROM jobs j JOIN files f ON f.id=j.file_id WHERE j.id=?",
            (job_id,),
        ).fetchone()
        if job is None or job["status"] != "processing":
            raise ValueError("The conversion job is unavailable.")
        source = contained_path(job["storage_path"])
        if not source.is_file() or source.stat().st_size <= 0:
            raise ValueError("The uploaded file is unavailable.")
        work_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        output_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        connection.execute(
            "UPDATE jobs SET stage='Converting document', updated_at=? WHERE id=?",
            (int(time.time()), job_id),
        )
        output, mime = convert(
            job["source_format"],
            job["target_format"],
            source,
            work_dir,
            json.loads(job["settings_json"]),
        )
        if output.stat().st_size > 200 * 1024 * 1024:
            raise ValueError("The converted file exceeds the maximum download size.")
        final_output = output_dir / output.name
        shutil.move(str(output), final_output)
        safe_stem = Path(job["original_name"]).stem
        safe_stem = "".join(
            char for char in safe_stem if char.isalnum() or char in ("-", "_", " ")
        )[:80].strip() or "converted-file"
        output_name = (
            f"{safe_stem}-{job['target_format']}-pages.zip"
            if final_output.suffix == ".zip"
            else f"{safe_stem}.{job['target_format']}"
        )
        connection.execute(
            "UPDATE jobs SET status='completed', stage='Conversion complete', result_path=?, "
            "output_name=?, output_mime=?, error_message=NULL, updated_at=? WHERE id=?",
            (str(final_output.resolve()), output_name, mime, int(time.time()), job_id),
        )
        return 0
    except Exception as error:
        LOGGER.warning("Job %s failed (%s): %s", job_id, type(error).__name__, str(error)[:500])
        connection.execute(
            "UPDATE jobs SET status='failed', stage='Conversion failed', "
            "error_message='The conversion could not be completed. Check the file and try again.', "
            "updated_at=? WHERE id=?",
            (int(time.time()), job_id),
        )
        shutil.rmtree(output_dir, ignore_errors=True)
        return 1
    finally:
        try:
            shutil.rmtree(work_dir)
        except FileNotFoundError:
            pass
        except OSError as cleanup_error:
            LOGGER.error("Temporary workspace for job %s could not be removed: %s", job_id, cleanup_error)
        connection.close()


if __name__ == "__main__":
    if len(sys.argv) != 2 or not re.fullmatch(r"[a-f0-9]{32}", sys.argv[1]):
        raise SystemExit("A valid conversion job ID is required.")
    raise SystemExit(execute(sys.argv[1]))
