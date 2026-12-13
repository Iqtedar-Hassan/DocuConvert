from __future__ import annotations

from pathlib import Path

import pymupdf
from docx import Document
from openpyxl import load_workbook
from pptx import Presentation

from converter.processors.pdf_processor import MAX_PAGES


def pdf_to_docx(source: Path, destination: Path) -> tuple[str, str]:
    document = Document()
    with pymupdf.open(source) as pdf:
        if not 1 <= pdf.page_count <= MAX_PAGES:
            raise ValueError(f"PDFs must contain between 1 and {MAX_PAGES} pages.")
        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()
            if text:
                for line in text.splitlines():
                    document.add_paragraph(line)
            if page_number < pdf.page_count:
                document.add_page_break()
    output = destination / "converted-text.docx"
    document.save(output)
    return str(output), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def pdf_to_text(source: Path, destination: Path) -> tuple[str, str]:
    chunks = []
    with pymupdf.open(source) as pdf:
        if not 1 <= pdf.page_count <= MAX_PAGES:
            raise ValueError(f"PDFs must contain between 1 and {MAX_PAGES} pages.")
        for page in pdf:
            chunks.append(page.get_text("text").strip())
    output = destination / "converted-text.txt"
    output.write_text("\n\n".join(chunks), encoding="utf-8")
    return str(output), "text/plain"


def docx_to_text(source: Path, destination: Path) -> tuple[str, str]:
    document = Document(source)
    lines = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            lines.append("\t".join(cell.text for cell in row.cells))
    output = destination / "converted-text.txt"
    output.write_text("\n".join(lines), encoding="utf-8")
    return str(output), "text/plain"


def pptx_to_text(source: Path, destination: Path) -> tuple[str, str]:
    presentation = Presentation(source)
    lines = []
    for slide_number, slide in enumerate(presentation.slides, start=1):
        lines.append(f"Slide {slide_number}")
        for shape in slide.shapes:
            if getattr(shape, "has_text_frame", False):
                text = shape.text.strip()
                if text:
                    lines.append(text)
            if getattr(shape, "has_table", False):
                for row in shape.table.rows:
                    lines.append("\t".join(cell.text for cell in row.cells))
    output = destination / "converted-text.txt"
    output.write_text("\n".join(lines), encoding="utf-8")
    return str(output), "text/plain"


def xlsx_to_text(source: Path, destination: Path) -> tuple[str, str]:
    workbook = load_workbook(source, read_only=True, data_only=True)
    lines = []
    try:
        for sheet in workbook.worksheets:
            lines.append(f"[{sheet.title}]")
            for row in sheet.iter_rows(values_only=True):
                values = ["" if value is None else str(value) for value in row]
                if any(values):
                    lines.append("\t".join(values))
    finally:
        workbook.close()
    output = destination / "converted-text.txt"
    output.write_text("\n".join(lines), encoding="utf-8")
    return str(output), "text/plain"
