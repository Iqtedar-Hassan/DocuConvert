from __future__ import annotations

import html
from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


MAX_TEXT_BYTES = 2 * 1024 * 1024


def _read_text(source: Path) -> str:
    raw = source.read_bytes()
    if not raw or len(raw) > MAX_TEXT_BYTES:
        raise ValueError("Text files must be non-empty and no larger than 2 MB.")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("Text files must use UTF-8 encoding.") from error


def text_to_docx(source: Path, destination: Path) -> tuple[str, str]:
    text = _read_text(source)
    document = Document()
    for line in text.splitlines() or [""]:
        document.add_paragraph(line)
    output = destination / "converted-text.docx"
    document.save(output)
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("The Word document was not generated.")
    return str(output), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _register_unicode_font() -> str:
    candidates = [
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/Library/Fonts/Arial.ttf"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            pdfmetrics.registerFont(TTFont("DocuConvertSans", str(candidate)))
            return "DocuConvertSans"
    raise RuntimeError("A Unicode TrueType font is required for text-to-PDF conversion.")


def text_to_pdf(source: Path, destination: Path) -> tuple[str, str]:
    text = _read_text(source)
    font_name = _register_unicode_font()
    styles = getSampleStyleSheet()
    styles["Normal"].fontName = font_name
    output = destination / "converted-text.pdf"
    story = []
    for line in text.splitlines() or [""]:
        story.append(Paragraph(html.escape(line) or "&#160;", styles["Normal"]))
        story.append(Spacer(1, 4))
    SimpleDocTemplate(str(output), pagesize=A4).build(story)
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("The PDF output was not generated.")
    return str(output), "application/pdf"
