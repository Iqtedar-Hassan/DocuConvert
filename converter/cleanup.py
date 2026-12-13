from __future__ import annotations

import shutil
import logging
import time

from converter.worker import connect, contained_path


LOGGER = logging.getLogger("docuconvert.cleanup")


def cleanup() -> int:
    connection = connect()
    now = int(time.time())
    try:
        expired_files = connection.execute(
            "SELECT f.id, f.storage_path FROM files f WHERE f.expires_at<=? "
            "AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.file_id=f.id AND j.status='processing')",
            (now,),
        ).fetchall()
        removable_files = []
        for row in expired_files:
            try:
                path = contained_path(row["storage_path"])
                if path.is_file():
                    path.unlink()
                removable_files.append(row["id"])
            except (OSError, ValueError) as error:
                LOGGER.error("Expired upload for file %s could not be removed: %s", row["id"], error)
        expired_jobs = connection.execute(
            "SELECT id, result_path FROM jobs WHERE expires_at<=? AND status!='processing'", (now,)
        ).fetchall()
        removable_jobs = []
        for row in expired_jobs:
            if row["result_path"]:
                try:
                    path = contained_path(row["result_path"])
                    if path.is_file():
                        path.unlink()
                    if path.parent.is_dir():
                        shutil.rmtree(path.parent)
                except (OSError, ValueError) as error:
                    LOGGER.error("Expired output for job %s could not be removed: %s", row["id"], error)
                    continue
            removable_jobs.append(row["id"])
        for job_id in removable_jobs:
            connection.execute("DELETE FROM jobs WHERE id=? AND status!='processing'", (job_id,))
        for file_id in removable_files:
            connection.execute(
                "DELETE FROM files WHERE id=? AND NOT EXISTS "
                "(SELECT 1 FROM jobs j WHERE j.file_id=files.id AND j.status='processing')",
                (file_id,),
            )
        return len(removable_files) + len(removable_jobs)
    finally:
        connection.close()


if __name__ == "__main__":
    print(f"Expired records processed: {cleanup()}")
