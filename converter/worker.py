from __future__ import annotations

import logging
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if os.environ.get("DOCUCONVERT_STORAGE_DIR"):
    DEFAULT_STORAGE = os.environ["DOCUCONVERT_STORAGE_DIR"]
elif os.name == "nt":
    DEFAULT_STORAGE = str(Path(os.environ.get("SystemDrive", "C:")) / "xampp" / "private" / "DocuConvert")
else:
    DEFAULT_STORAGE = str(Path(os.getenv("TMPDIR", "/tmp")) / "DocuConvert-private")
STORAGE = Path(DEFAULT_STORAGE).resolve()
DATABASE = Path(os.environ.get("DOCUCONVERT_DATABASE_PATH", str(STORAGE / "jobs.sqlite"))).resolve()
TTL = int(os.environ.get("DOCUCONVERT_JOB_TTL_SECONDS", "7200"))
POLL_SECONDS = 1.0
HEARTBEAT_INTERVAL = 5.0
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
LOGGER = logging.getLogger("docuconvert.worker")

SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
  id TEXT PRIMARY KEY, token_hash TEXT NOT NULL, original_name TEXT NOT NULL,
  source_format TEXT NOT NULL, mime_type TEXT NOT NULL, size_bytes INTEGER NOT NULL,
  storage_path TEXT NOT NULL, created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY, token_hash TEXT NOT NULL, file_id TEXT NOT NULL REFERENCES files(id) ON DELETE CASCADE,
  target_format TEXT NOT NULL, settings_json TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('pending','processing','completed','failed','expired')),
  stage TEXT NOT NULL, result_path TEXT, output_name TEXT, output_mime TEXT, error_message TEXT,
  created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL, expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS jobs_queue ON jobs(status, created_at);
CREATE INDEX IF NOT EXISTS files_expiry ON files(expires_at);
CREATE INDEX IF NOT EXISTS jobs_expiry ON jobs(expires_at);
"""


def connect() -> sqlite3.Connection:
    STORAGE.mkdir(mode=0o700, parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE, timeout=5, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    journal_mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
    if journal_mode.lower() != "wal":
        connection.execute("PRAGMA journal_mode = WAL")
    schema_version = connection.execute("PRAGMA user_version").fetchone()[0]
    if schema_version < 1:
        connection.executescript(
            "BEGIN IMMEDIATE;\n" + SCHEMA + "\nPRAGMA user_version = 1;\nCOMMIT;"
        )
    return connection


def contained_path(raw_path: str) -> Path:
    path = Path(raw_path).resolve()
    if STORAGE not in path.parents:
        raise ValueError("The queued file is outside private storage.")
    return path


def heartbeat() -> None:
    heartbeat_path = STORAGE / "worker.heartbeat"
    if heartbeat_path.is_symlink():
        raise RuntimeError("The private worker heartbeat file is invalid.")
    if not heartbeat_path.exists():
        heartbeat_path.touch(mode=0o600)
    if heartbeat_path.is_symlink() or heartbeat_path.stat().st_size > 32:
        raise RuntimeError("The private worker heartbeat file is invalid.")
    if not heartbeat_path.write_text(str(int(time.time())), encoding="ascii"):
        raise RuntimeError("The worker heartbeat could not be updated.")


def claim_job(connection: sqlite3.Connection) -> sqlite3.Row | None:
    connection.execute("BEGIN IMMEDIATE")
    try:
        job = connection.execute(
            "SELECT j.id, j.file_id, j.target_format, j.settings_json, j.expires_at, "
            "f.storage_path, f.original_name, f.source_format "
            "FROM jobs j JOIN files f ON f.id=j.file_id "
            "WHERE j.status='pending' AND j.expires_at>? AND f.expires_at>? "
            "ORDER BY j.created_at LIMIT 1",
            (int(time.time()), int(time.time())),
        ).fetchone()
        if job is not None:
            connection.execute(
                "UPDATE jobs SET status='processing', stage='Preparing document', updated_at=? WHERE id=? AND status='pending'",
                (int(time.time()), job["id"]),
            )
        connection.commit()
        return job
    except Exception:
        connection.rollback()
        raise


def mark_failed(connection: sqlite3.Connection, job_id: str, message: str) -> None:
    connection.execute(
        "UPDATE jobs SET status='failed', stage='Conversion failed', error_message=?, updated_at=? WHERE id=?",
        (message, int(time.time()), job_id),
    )


def remove_tree(path: Path, label: str) -> None:
    try:
        shutil.rmtree(path)
    except FileNotFoundError:
        return
    except OSError as error:
        LOGGER.error("%s could not be removed: %s", label, error)


def process_job(connection: sqlite3.Connection, job: sqlite3.Row) -> None:
    job_id = job["id"]
    output_dir = STORAGE / "converted" / job_id
    try:
        output_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        command = [sys.executable, "-m", "converter.execute_job", job_id]
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        deadline = time.monotonic() + 150
        while process.poll() is None and time.monotonic() < deadline:
            try:
                process.wait(timeout=HEARTBEAT_INTERVAL)
            except subprocess.TimeoutExpired:
                heartbeat()
        if process.poll() is None:
            process.kill()
            process.wait()
            raise subprocess.TimeoutExpired(command, 150)
        stdout, stderr = process.communicate()
        if process.returncode != 0:
            raise subprocess.CalledProcessError(
                process.returncode, command, output=stdout, stderr=stderr
            )
    except subprocess.TimeoutExpired:
        LOGGER.warning("Job %s exceeded its conversion time limit.", job_id)
        mark_failed(connection, job_id, "The conversion could not be completed. Check the file and try again.")
        remove_tree(output_dir, f"Failed output for job {job_id}")
    except subprocess.CalledProcessError as error:
        diagnostic = (error.stderr or error.output or "").strip()
        LOGGER.warning(
            "Job %s failed inside the isolated conversion process%s.",
            job_id,
            f": {diagnostic[-1000:]}" if diagnostic else "",
        )
        mark_failed(connection, job_id, "The conversion could not be completed. Check the file and try again.")
        remove_tree(output_dir, f"Failed output for job {job_id}")


def expire_jobs(connection: sqlite3.Connection) -> None:
    now = int(time.time())
    expired = connection.execute(
        "SELECT id, result_path FROM jobs WHERE expires_at<=? AND status!='processing'", (now,)
    ).fetchall()
    for job in expired:
        removable = True
        if job["result_path"]:
            try:
                path = contained_path(job["result_path"])
                if path.is_file():
                    path.unlink()
                if path.parent.is_dir():
                    shutil.rmtree(path.parent)
            except (OSError, ValueError):
                LOGGER.warning("Expired output for job %s could not be removed.", job["id"])
                removable = False
        if removable:
            connection.execute(
                "DELETE FROM jobs WHERE id=? AND status!='processing'", (job["id"],)
            )

    expired_files = connection.execute(
        "SELECT f.id, f.storage_path FROM files f WHERE f.expires_at<=? "
        "AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.file_id=f.id AND j.status='processing')",
        (now,),
    ).fetchall()
    removable_files = []
    for file in expired_files:
        try:
            path = contained_path(file["storage_path"])
            if path.is_file():
                path.unlink()
            removable_files.append(file["id"])
        except (OSError, ValueError) as error:
            LOGGER.error("Expired upload for file %s could not be removed: %s", file["id"], error)
    for file_id in removable_files:
        connection.execute(
            "DELETE FROM files WHERE id=? "
            "AND NOT EXISTS (SELECT 1 FROM jobs j WHERE j.file_id=files.id AND j.status='processing')",
            (file_id,),
        )


def run() -> None:
    connection = connect()
    LOGGER.info("Conversion worker started.")
    last_heartbeat = 0.0
    try:
        while True:
            if time.monotonic() - last_heartbeat >= HEARTBEAT_INTERVAL:
                heartbeat()
                last_heartbeat = time.monotonic()
            expire_jobs(connection)
            job = claim_job(connection)
            if job is None:
                time.sleep(POLL_SECONDS)
                continue
            process_job(connection, job)
    except KeyboardInterrupt:
        LOGGER.info("Conversion worker stopped.")
    finally:
        connection.close()


if __name__ == "__main__":
    run()
