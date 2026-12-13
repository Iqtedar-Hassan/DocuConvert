from __future__ import annotations

import zipfile
import os
from pathlib import Path

import pymupdf


MAX_PAGES = min(50, max(1, int(os.environ.get("DOCUCONVERT_MAX_PDF_PAGES", "50"))))
MAX_PAGE_PIXELS = 30_000_000
MAX_DOCUMENT_PIXELS = 100_000_000


def pdf_to_images(source: Path, destination: Path, target: str, settings: dict) -> tuple[str, str]:
    dpi = settings.get("dpi", 144)
    if isinstance(dpi, bool) or not isinstance(dpi, int) or dpi not in (96, 144, 200):
        raise ValueError("Choose a supported image resolution.")

    document = pymupdf.open(source)
    try:
        if document.page_count < 1 or document.page_count > MAX_PAGES:
            raise ValueError(f"PDFs must contain between 1 and {MAX_PAGES} pages.")
        image_extension = "jpg" if target == "jpg" else "png"
        image_files = []
        total_pixels = 0
        scale = dpi / 72
        for page_number, page in enumerate(document, start=1):
            rectangle = page.rect
            if rectangle.width <= 0 or rectangle.height <= 0:
                raise ValueError("A PDF page has invalid dimensions.")
            page_pixels = rectangle.width * scale * rectangle.height * scale
            total_pixels += page_pixels
            if page_pixels > MAX_PAGE_PIXELS or total_pixels > MAX_DOCUMENT_PIXELS:
                raise ValueError("A page exceeds the allowed rendered image dimensions.")
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
            image_path = destination / f"page-{page_number:03d}.{image_extension}"
            pixmap.save(image_path)
            image_files.append(image_path)

        archive_path = destination / f"converted-pages-{image_extension}.zip"
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for image_path in image_files:
                archive.write(image_path, image_path.name)
        if not archive_path.is_file() or archive_path.stat().st_size == 0:
            raise RuntimeError("The PDF page archive was not generated.")
        return str(archive_path), f"application/zip"
    finally:
        document.close()
