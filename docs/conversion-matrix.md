# Verified conversion compatibility

This table lists implemented routes. The API further filters the routes based on locally available Python packages and system executables.

| Input | Output | Processor | Availability requirement | Result and limitations |
|---|---|---|---|---|
| PDF | DOCX | PyMuPDF + python-docx | `pymupdf` and `docx` importable | Searchable text in an editable Word package; layout is not reconstructed |
| PDF | TXT | PyMuPDF | `pymupdf` importable | Searchable text extracted page-by-page |
| PDF | JPEG | PyMuPDF | `pymupdf` importable | All pages in a ZIP; rasterized, not editable |
| PDF | PNG | PyMuPDF | `pymupdf` importable | All pages in a ZIP; rasterized, not editable |
| JPEG | PDF | Pillow | `PIL` importable | Image placed on one PDF page |
| PNG | PDF | Pillow | `PIL` importable | Image placed on one PDF page |
| JPEG | PNG | Pillow | `PIL` importable | Re-encoded PNG |
| PNG | JPEG | Pillow | `PIL` importable | Re-encoded JPEG |
| TXT | PDF | ReportLab | `reportlab` importable and Unicode font available | Paginated text; font coverage varies |
| TXT | DOCX | python-docx | `docx` importable | Editable text paragraphs; original formatting does not exist |
| DOCX | PDF | LibreOffice | `soffice` available and `pymupdf` importable | Office rendering; verify layout with representative files |
| DOCX | TXT | python-docx | `docx` importable | Paragraph and table text |
| DOCX | JPEG/PNG | LibreOffice + PyMuPDF | `soffice` and `pymupdf` available | Rendered pages in a ZIP |
| PPTX | PDF | LibreOffice | `soffice` available and `pymupdf` importable | Office rendering; verify layout with representative files |
| PPTX | TXT | python-pptx | `pptx` importable | Slide text and table text |
| PPTX | JPEG/PNG | LibreOffice + PyMuPDF | `soffice` and `pymupdf` available | Rendered slides in a ZIP |
| XLSX | PDF | LibreOffice | `soffice` available and `pymupdf` importable | Spreadsheet print layout may vary |
| XLSX | TXT | openpyxl | `openpyxl` importable | Sheet names and tab-separated cell rows |
| XLSX | JPEG/PNG | LibreOffice + PyMuPDF | `soffice` and `pymupdf` available | Rendered sheets in a ZIP |
| DOC/PPT/XLS | DOCX/PPTX/XLSX | LibreOffice | `soffice` available | Legacy Office to OOXML |
| DOC/PPT/XLS | PDF/TXT/JPEG/PNG | LibreOffice + PyMuPDF | `soffice` and `pymupdf` available | Legacy Office rendering or extracted text |

PDF image conversion accepts 1–50 pages, 96/144/200 DPI, at most 30 million pixels per rendered page, and at most 100 million rendered pixels per document. Images are limited to 10,000 pixels per dimension and 50 million total pixels.

All unlisted pairs—including generic Office reconstruction, image-to-editable documents, and OCR output—are unsupported. The OCR helper is not included in the capability matrix and does not enable a conversion route.
