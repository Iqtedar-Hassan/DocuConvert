from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path


def extract_text(image_path: Path, language: str = "eng") -> str:
    if importlib.util.find_spec("pytesseract") is None or shutil.which("tesseract") is None:
        raise RuntimeError("OCR requires both the pytesseract package and the Tesseract executable.")
    from PIL import Image
    import pytesseract

    with Image.open(image_path) as image:
        if image.width * image.height > 50_000_000:
            raise ValueError("The image is too large for OCR.")
        return pytesseract.image_to_string(image, lang=language, timeout=30)
