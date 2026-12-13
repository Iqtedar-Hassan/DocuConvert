from __future__ import annotations

from pathlib import Path

from converter.processors.document_processor import (
    docx_to_text,
    pdf_to_docx,
    pdf_to_text,
    pptx_to_text,
    xlsx_to_text,
)
from converter.processors.image_processor import image_to_image, image_to_pdf
from converter.processors.office_processor import (
    office_to_images,
    office_to_office,
    office_to_pdf,
    office_to_text,
)
from converter.processors.pdf_processor import pdf_to_images
from converter.processors.text_processor import text_to_docx, text_to_pdf


def convert(source_format: str, target_format: str, source: Path, destination: Path, settings: dict) -> tuple[Path, str]:
    destination.mkdir(parents=True, exist_ok=True)
    route = (source_format, target_format)
    if route == ("pdf", "docx"):
        output, mime = pdf_to_docx(source, destination)
    elif route == ("pdf", "txt"):
        output, mime = pdf_to_text(source, destination)
    elif route == ("pdf", "jpg") or route == ("pdf", "png"):
        output, mime = pdf_to_images(source, destination, target_format, settings)
    elif route in {("jpg", "pdf"), ("png", "pdf")}:
        output, mime = image_to_pdf(source, destination)
    elif route in {("jpg", "png"), ("png", "jpg")}:
        output, mime = image_to_image(source, destination, target_format)
    elif route == ("txt", "pdf"):
        output, mime = text_to_pdf(source, destination)
    elif route == ("txt", "docx"):
        output, mime = text_to_docx(source, destination)
    elif route == ("docx", "txt"):
        output, mime = docx_to_text(source, destination)
    elif route == ("pptx", "txt"):
        output, mime = pptx_to_text(source, destination)
    elif route == ("xlsx", "txt"):
        output, mime = xlsx_to_text(source, destination)
    elif route in {("doc", "docx"), ("ppt", "pptx"), ("xls", "xlsx")}:
        output, mime = office_to_office(source, destination, target_format)
    elif route in {
        ("doc", "pdf"), ("docx", "pdf"), ("ppt", "pdf"),
        ("pptx", "pdf"), ("xls", "pdf"), ("xlsx", "pdf"),
    }:
        output, mime = office_to_pdf(source, destination, target_format)
    elif route in {
        ("doc", "txt"), ("ppt", "txt"), ("xls", "txt"),
    }:
        output, mime = office_to_text(source, destination)
    elif route in {
        ("doc", "jpg"), ("doc", "png"), ("docx", "jpg"), ("docx", "png"),
        ("ppt", "jpg"), ("ppt", "png"), ("pptx", "jpg"), ("pptx", "png"),
        ("xls", "jpg"), ("xls", "png"), ("xlsx", "jpg"), ("xlsx", "png"),
    }:
        output, mime = office_to_images(source, destination, target_format, settings)
    else:
        raise ValueError("This conversion combination is not supported.")
    output_path = Path(output)
    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError("The conversion output could not be verified.")
    return output_path, mime
