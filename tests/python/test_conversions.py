import tempfile
import unittest
import zipfile
from pathlib import Path

from converter.conversions import convert
from converter.registry import route_capabilities
import pymupdf
from PIL import Image
from docx import Document
from openpyxl import Workbook
from pptx import Presentation


def available(source, target):
    return any(item["source"] == source and item["target"] == target and item["available"] for item in route_capabilities())


class ConversionTests(unittest.TestCase):
    def test_pdf_to_text_extracts_searchable_content(self):
        if not available("pdf", "txt"):
            self.skipTest("PyMuPDF is not installed")
        from reportlab.pdfgen.canvas import Canvas

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.pdf"
            canvas = Canvas(str(source))
            canvas.drawString(50, 750, "Extracted PDF text")
            canvas.save()
            output, mime = convert("pdf", "txt", source, root / "out", {})
            self.assertEqual(mime, "text/plain")
            self.assertIn("Extracted PDF text", output.read_text(encoding="utf-8"))

    def test_pdf_to_docx_generates_editable_document(self):
        if not available("pdf", "docx"):
            self.skipTest("PyMuPDF or python-docx is not installed")
        from reportlab.pdfgen.canvas import Canvas

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.pdf"
            canvas = Canvas(str(source))
            canvas.drawString(50, 750, "Editable PDF text")
            canvas.save()
            output, mime = convert("pdf", "docx", source, root / "out", {})
            self.assertEqual(
                mime,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
            document = Document(output)
            self.assertIn("Editable PDF text", "\n".join(p.text for p in document.paragraphs))

    def test_text_to_pdf_generates_searchable_document(self):
        if not available("txt", "pdf"):
            self.skipTest("ReportLab or a Unicode font is not available")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "notes.txt"
            source.write_text("A converted paragraph.\nSecond searchable line.", encoding="utf-8")
            output, mime = convert("txt", "pdf", source, root / "out", {})
            self.assertEqual(mime, "application/pdf")
            with pymupdf.open(output) as document:
                self.assertIn("A converted paragraph.", document[0].get_text())

    def test_text_to_docx_generates_word_package_when_dependency_exists(self):
        if not available("txt", "docx"):
            self.skipTest("python-docx is not installed")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "notes.txt"
            source.write_text("A converted paragraph.\nA second line.", encoding="utf-8")
            output, mime = convert("txt", "docx", source, root / "out", {})
            self.assertEqual(mime, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
            self.assertTrue(zipfile.is_zipfile(output))

    def test_image_to_pdf_generates_readable_page(self):
        if not available("png", "pdf"):
            self.skipTest("Pillow is not installed")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "sample.png"
            Image.new("RGB", (200, 120), color="white").save(source)
            output, mime = convert("png", "pdf", source, root / "out", {})
            self.assertEqual(mime, "application/pdf")
            with pymupdf.open(output) as document:
                self.assertEqual(document.page_count, 1)

    def test_jpeg_to_png_generates_png_image(self):
        if not available("jpg", "png"):
            self.skipTest("Pillow is not installed")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "sample.jpg"
            Image.new("RGB", (80, 60), color="red").save(source)
            output, mime = convert("jpg", "png", source, root / "out", {})
            self.assertEqual(mime, "image/png")
            with Image.open(output) as converted:
                self.assertEqual(converted.format, "PNG")

    def test_docx_to_text_extracts_paragraph_and_table_text(self):
        if not available("docx", "txt"):
            self.skipTest("python-docx is not installed")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.docx"
            document = Document()
            document.add_paragraph("Document paragraph")
            table = document.add_table(rows=1, cols=2)
            table.rows[0].cells[0].text = "First"
            table.rows[0].cells[1].text = "Second"
            document.save(source)
            output, mime = convert("docx", "txt", source, root / "out", {})
            self.assertEqual(mime, "text/plain")
            text = output.read_text(encoding="utf-8")
            self.assertIn("Document paragraph", text)
            self.assertIn("First\tSecond", text)

    def test_pptx_to_text_extracts_slide_text(self):
        if not available("pptx", "txt"):
            self.skipTest("python-pptx is not installed")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.pptx"
            presentation = Presentation()
            slide = presentation.slides.add_slide(presentation.slide_layouts[1])
            slide.shapes.title.text = "Presentation title"
            slide.placeholders[1].text = "Slide body"
            presentation.save(source)
            output, mime = convert("pptx", "txt", source, root / "out", {})
            self.assertEqual(mime, "text/plain")
            text = output.read_text(encoding="utf-8")
            self.assertIn("Presentation title", text)
            self.assertIn("Slide body", text)

    def test_xlsx_to_text_exports_worksheet_rows(self):
        if not available("xlsx", "txt"):
            self.skipTest("openpyxl is not installed")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Values"
            sheet.append(["Name", "Amount"])
            sheet.append(["Example", 42])
            workbook.save(source)
            output, mime = convert("xlsx", "txt", source, root / "out", {})
            self.assertEqual(mime, "text/plain")
            text = output.read_text(encoding="utf-8")
            self.assertIn("[Values]", text)
            self.assertIn("Name\tAmount", text)
            self.assertIn("Example\t42", text)

    def test_pdf_to_png_returns_all_pages_in_a_zip(self):
        if not available("pdf", "png"):
            self.skipTest("PyMuPDF is not installed")
        from reportlab.pdfgen.canvas import Canvas

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "two-pages.pdf"
            canvas = Canvas(str(source))
            canvas.drawString(50, 750, "First page")
            canvas.showPage()
            canvas.drawString(50, 750, "Second page")
            canvas.save()
            output, mime = convert("pdf", "png", source, root / "out", {"dpi": 96})
            self.assertEqual(mime, "application/zip")
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(archive.namelist(), ["page-001.png", "page-002.png"])


if __name__ == "__main__":
    unittest.main()
