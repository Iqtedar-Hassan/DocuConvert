from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pymupdf

from converter.registry import libreoffice_path
from converter.processors.pdf_processor import MAX_PAGES, pdf_to_images
from converter.processors.document_processor import pdf_to_text


def office_to_pdf(source: Path, destination: Path, target: str) -> tuple[str, str]:
    executable = libreoffice_path()
    if executable is None:
        raise RuntimeError("LibreOffice is not installed; this Office-to-PDF route is unavailable.")
    profile = (destination / "lo-profile").resolve().as_uri()
    command = [
        executable,
        f"-env:UserInstallation={profile}",
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        str(destination),
        str(source),
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            check=False,
            timeout=120,
            cwd=destination,
            env={**os.environ, "HOME": str(destination)},
        )
    except subprocess.TimeoutExpired as error:
        raise TimeoutError("The Office conversion exceeded its time limit.") from error
    output = destination / f"{source.stem}.pdf"
    if result.returncode != 0 or not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("LibreOffice could not convert this document.")
    try:
        with pymupdf.open(output) as pdf:
            if not 1 <= pdf.page_count <= MAX_PAGES:
                raise ValueError(f"Office output must contain between 1 and {MAX_PAGES} pages.")
    except Exception as error:
        output.unlink(missing_ok=True)
        if isinstance(error, ValueError):
            raise
        raise RuntimeError("The generated PDF could not be verified.") from error
    return str(output), "application/pdf"


def office_to_office(source: Path, destination: Path, target: str) -> tuple[str, str]:
    executable = libreoffice_path()
    if executable is None:
        raise RuntimeError("LibreOffice is not installed; this Office conversion route is unavailable.")
    profile = (destination / "lo-profile").resolve().as_uri()
    command = [
        executable,
        f"-env:UserInstallation={profile}",
        "--headless",
        "--convert-to",
        target,
        "--outdir",
        str(destination),
        str(source),
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            check=False,
            timeout=120,
            cwd=destination,
            env={**os.environ, "HOME": str(destination)},
        )
    except subprocess.TimeoutExpired as error:
        raise TimeoutError("The Office conversion exceeded its time limit.") from error
    output = destination / f"{source.stem}.{target}"
    if result.returncode != 0 or not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("LibreOffice could not convert this document.")
    mime = {
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }[target]
    return str(output), mime


def office_to_text(source: Path, destination: Path) -> tuple[str, str]:
    pdf, _ = office_to_pdf(source, destination, "pdf")
    output, mime = pdf_to_text(Path(pdf), destination)
    Path(pdf).unlink(missing_ok=True)
    return output, mime


def office_to_images(
    source: Path, destination: Path, target: str, settings: dict
) -> tuple[str, str]:
    pdf, _ = office_to_pdf(source, destination, "pdf")
    output, mime = pdf_to_images(Path(pdf), destination, target, settings)
    Path(pdf).unlink(missing_ok=True)
    return output, mime
