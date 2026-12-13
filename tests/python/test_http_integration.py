from __future__ import annotations

import json
import io
import os
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import pymupdf
from docx import Document


ROOT = Path(__file__).resolve().parents[2]
PHP = Path(os.environ.get("DOCUCONVERT_TEST_PHP", r"C:\xampp\php\php.exe"))
PYTHON = Path(os.environ.get("DOCUCONVERT_TEST_PYTHON", ROOT / ".venv" / "Scripts" / "python.exe"))


@unittest.skipUnless(PHP.is_file() and PYTHON.is_file(), "Local PHP and project Python runtimes are required.")
class HttpIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = Path(tempfile.mkdtemp(prefix="docuconvert-http-test-"))
        cls.storage = cls.temporary / "private"
        cls.environment = os.environ.copy()
        cls.environment["DOCUCONVERT_STORAGE_DIR"] = str(cls.storage)
        cls.environment["DOCUCONVERT_PYTHON"] = str(PYTHON)
        cls.environment["DOCUCONVERT_DATABASE_PATH"] = str(cls.storage / "jobs.sqlite")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            cls.port = sock.getsockname()[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.server_log_path = cls.temporary / "php-server.log"
        cls.server_log = cls.server_log_path.open("w+", encoding="utf-8")
        cls.server = subprocess.Popen(
            [
                str(PHP),
                "-d",
                "extension=zip",
                "-S",
                f"127.0.0.1:{cls.port}",
                "-t",
                "public",
                "public/router.php",
            ],
            cwd=ROOT,
            env=cls.environment,
            stdout=subprocess.DEVNULL,
            stderr=cls.server_log,
        )
        cls.worker = subprocess.Popen(
            [str(PYTHON), "-m", "converter.worker"],
            cwd=ROOT,
            env=cls.environment,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if cls.server.poll() is not None or cls.worker.poll() is not None:
                cls.tearDownClass()
                raise RuntimeError("The PHP API server or conversion worker exited during startup.")
            try:
                with urllib.request.urlopen(f"{cls.base_url}/", timeout=1) as response:
                    if response.status == 200:
                        break
            except (OSError, urllib.error.URLError):
                time.sleep(0.2)
        else:
            cls.tearDownClass()
            raise RuntimeError("The PHP API server did not become ready.")

    @classmethod
    def tearDownClass(cls):
        for process in (getattr(cls, "worker", None), getattr(cls, "server", None)):
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
        temporary = getattr(cls, "temporary", None)
        if temporary is not None:
            shutil.rmtree(temporary, ignore_errors=True)

    def request(self, path, *, method="GET", body=None, headers=None, expected=200, timeout=30):
        request = urllib.request.Request(
            f"{self.base_url}{path}", data=body, headers=headers or {}, method=method
        )
        try:
            response = urllib.request.urlopen(request, timeout=timeout)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            payload = response.read()
            if response.status != expected:
                self.server_log.flush()
                self.fail(
                    f"Expected HTTP {expected}, received {response.status}: "
                    f"{payload.decode('utf-8', 'replace')}\n{self.server_log_path.read_text(encoding='utf-8')}"
                )
            return payload, response.headers

    def upload(self, name, content, mime):
        boundary = "DocuConvertTestBoundary"
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{name}"\r\n'
            f"Content-Type: {mime}\r\n\r\n"
        ).encode() + content + f"\r\n--{boundary}--\r\n".encode()
        response, _ = self.request(
            "/api/upload.php",
            method="POST",
            body=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            expected=201,
        )
        return json.loads(response)["data"]

    def create_job(self, uploaded, target):
        body = json.dumps({
            "file_id": uploaded["file_id"],
            "file_token": uploaded["file_token"],
            "target": target,
            "settings": {"dpi": 96} if uploaded["format"] == "pdf" else {},
        }).encode()
        response, _ = self.request(
            "/api/convert.php",
            method="POST",
            body=body,
            headers={"Content-Type": "application/json"},
            expected=202,
        )
        return json.loads(response)["data"]

    def wait_for_job(self, job):
        headers = {"X-Job-Token": job["job_token"]}
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            body, _ = self.request(
                f"/api/status.php?job_id={job['job_id']}", headers=headers
            )
            status = json.loads(body)["data"]
            if status["status"] in ("completed", "failed", "expired"):
                return status
            time.sleep(0.2)
        self.fail("Conversion job did not finish in time.")

    def test_upload_jobs_authorization_download_and_cleanup(self):
        index, _ = self.request("/")
        self.assertIn(b"DocuConvert", index)
        css, css_headers = self.request("/assets/css/app.css")
        self.assertIn(b".converter-card", css)
        self.assertIn("text/css", css_headers.get("Content-Type", ""))
        javascript, javascript_headers = self.request("/assets/js/app.js")
        self.assertIn(b"createJob", javascript)
        self.assertIn("application/javascript", javascript_headers.get("Content-Type", ""))

        formats, _ = self.request("/api/formats.php?source=pdf")
        available = {route["target"] for route in json.loads(formats)["data"]["routes"]}
        self.assertIn("png", available)
        self.assertIn("docx", available)
        self.assertIn("txt", available)

        text = self.upload("sample.txt", "A test document.\nSecond line.".encode(), "text/plain")
        unsupported_body = json.dumps({
            "file_id": text["file_id"],
            "file_token": text["file_token"],
            "target": "pptx",
            "settings": {},
        }).encode()
        self.request(
            "/api/convert.php",
            method="POST",
            body=unsupported_body,
            headers={"Content-Type": "application/json"},
            expected=422,
        )
        job = self.create_job(text, "docx")
        completed = self.wait_for_job(job)
        self.assertEqual(completed["status"], "completed")

        headers = {"X-Job-Token": job["job_token"]}
        download, download_headers = self.request(
            f"/api/download.php?job_id={job['job_id']}", headers=headers
        )
        self.assertIn("application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                      download_headers.get("Content-Type", ""))
        self.assertTrue(zipfile.is_zipfile(__import__("io").BytesIO(download)))

        docx_buffer = io.BytesIO()
        document = Document()
        document.add_paragraph("A valid Office document")
        document.save(docx_buffer)
        office = self.upload(
            "sample.docx",
            docx_buffer.getvalue(),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        self.assertEqual(office["format"], "docx")

        self.request(
            f"/api/status.php?job_id={job['job_id']}",
            headers={"X-Job-Token": "0" * 64},
            expected=404,
        )
        self.request(
            f"/api/download.php?job_id={job['job_id']}",
            headers={"X-Job-Token": "0" * 64},
            expected=404,
        )

        pdf = pymupdf.open()
        for label in ("First page", "Second page"):
            page = pdf.new_page()
            page.insert_text((72, 72), label)
        pdf_bytes = pdf.tobytes()
        pdf.close()
        source = self.upload("two-pages.pdf", pdf_bytes, "application/pdf")
        image_job = self.create_job(source, "png")
        image_status = self.wait_for_job(image_job)
        self.assertEqual(image_status["status"], "completed")
        image_zip, _ = self.request(
            f"/api/download.php?job_id={image_job['job_id']}",
            headers={"X-Job-Token": image_job["job_token"]},
        )
        with zipfile.ZipFile(__import__("io").BytesIO(image_zip)) as archive:
            self.assertEqual(archive.namelist(), ["page-001.png", "page-002.png"])

        invalid = (
            b"--BadBoundary\r\n"
            b'Content-Disposition: form-data; name="file"; filename="fake.pdf"\r\n'
            b"Content-Type: application/pdf\r\n\r\nnot a pdf\r\n"
            b"--BadBoundary--\r\n"
        )
        self.request(
            "/api/upload.php",
            method="POST",
            body=invalid,
            headers={"Content-Type": "multipart/form-data; boundary=BadBoundary"},
            expected=400,
        )

        oversized = (
            b"--OversizedBoundary\r\n"
            b'Content-Disposition: form-data; name="file"; filename="oversized.pdf"\r\n'
            b"Content-Type: application/pdf\r\n\r\n"
            + (b"x" * (21 * 1024 * 1024))
            + b"\r\n--OversizedBoundary--\r\n"
        )
        self.request(
            "/api/upload.php",
            method="POST",
            body=oversized,
            headers={"Content-Type": "multipart/form-data; boundary=OversizedBoundary"},
            expected=400,
            timeout=90,
        )

        invalid_office = (
            b"--BadOfficeBoundary\r\n"
            b'Content-Disposition: form-data; name="file"; filename="fake.docx"\r\n'
            b"Content-Type: application/vnd.openxmlformats-officedocument.wordprocessingml.document\r\n\r\n"
            b"not a docx\r\n"
            b"--BadOfficeBoundary--\r\n"
        )
        self.request(
            "/api/upload.php",
            method="POST",
            body=invalid_office,
            headers={"Content-Type": "multipart/form-data; boundary=BadOfficeBoundary"},
            expected=400,
        )

        uploaded_paths = list((self.storage / "uploads").glob("*"))
        output_paths = list((self.storage / "converted").rglob("*"))
        self.assertTrue(uploaded_paths)
        self.assertTrue(output_paths)
        with __import__("sqlite3").connect(self.storage / "jobs.sqlite") as db:
            db.execute("UPDATE files SET expires_at=0")
            db.execute("UPDATE jobs SET expires_at=0")
        cleanup = subprocess.run(
            [str(PYTHON), "-m", "converter.cleanup"],
            cwd=ROOT,
            env=self.environment,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("Expired records processed:", cleanup.stdout)
        with __import__("sqlite3").connect(self.storage / "jobs.sqlite") as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM files").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0], 0)
        self.assertFalse(any(path.exists() for path in uploaded_paths))
        self.assertFalse(any(path.is_file() for path in output_paths))


if __name__ == "__main__":
    unittest.main()
