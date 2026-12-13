# Manual UI test checklist

- [ ] Load the app through the configured Apache virtual host; confirm assets load and private directories are not web-accessible.
- [ ] Navigate the page using only a keyboard; confirm focus visibility, file browse activation, format selection, and status announcements.
- [ ] Try an unsupported extension, empty file, oversized file, and a file with a mismatched signature; each should be rejected with a clear message.
- [ ] Upload a valid supported file; confirm filename, detected format, and size.
- [ ] Confirm unavailable output cards are disabled and their explanations are accessible.
- [ ] Select an available route; confirm only relevant settings appear.
- [ ] Submit while the worker is stopped; confirm the API explains how to recover.
- [ ] Start the worker, convert a text file to PDF/DOCX, and verify the actual downloaded file.
- [ ] Convert a multi-page PDF to PNG or JPEG; confirm the download is a ZIP containing every page.
- [ ] Retry a failed conversion; confirm a new job is created.
- [ ] Attempt status/download with a wrong token and after expiry; access must be denied.
- [ ] Use remove, replace, convert-another, and mobile navigation actions.
- [ ] Test narrow mobile and tablet widths, reduced-motion mode, and high zoom.
- [ ] Run CLI cleanup and confirm expired records and files are removed while active work remains.
