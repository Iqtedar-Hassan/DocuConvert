# Troubleshooting

## The page loads without styles or scripts

- Confirm Apache's `DocumentRoot` points to `public/`.
- Confirm the virtual host aliases `/assets/` to `frontend/assets/`.
- Open the browser network panel and check that `/assets/css/app.css` and `/assets/js/app.js` return HTTP 200.
- Ensure `mod_alias` is enabled and the example paths match this installation.

## No output formats are available

The interface intentionally shows only routes whose Python packages and system tools are detected. Run:

```powershell
.\.venv\Scripts\python.exe converter\main.py --capabilities
```

Install the project's Python requirements into the same environment used by the worker, then restart it. Office-to-PDF additionally needs LibreOffice installed and discoverable on `PATH`, or `DOCUCONVERT_LIBREOFFICE_PATH` set in the PHP and worker environments.

## The upload is rejected

- Check the extension, MIME type, and file signature; renaming an unsupported or malformed file does not convert it.
- Confirm PHP's `upload_max_filesize` and `post_max_size` are sufficient; the default application limit is 20 MiB.
- The virtual host request-body limit must allow the multipart overhead (the example allows 22 MiB).
- PHP's `fileinfo` extension is required.
- Office files require `ZipArchive`; in XAMPP, enable `extension=zip` in `php.ini` if `php_zip.dll` is available, then restart Apache.
- Office archives expanding beyond 100 MiB or containing more than 5,000 members are rejected.

## The application reports that the worker is stopped

Start the worker from the project root and leave it running:

```powershell
.\.venv\Scripts\python.exe -m converter.worker
```

Apache/PHP and the worker must use the same Python executable, private storage directory, and SQLite database path. The heartbeat is stored inside private storage and expires after 20 seconds without updates.

## A conversion fails

- Verify that the input opens in a normal reader and is not encrypted or damaged.
- Inspect worker output for the job error; application logs do not include document contents or private paths.
- PDF image routes accept at most 50 pages, 200 DPI, 30 million pixels per page, and 100 million rendered pixels per document.
- Text inputs must be valid UTF-8 and no larger than 2 MiB.
- Image inputs must be a supported single-frame JPEG/PNG and fit the dimension/pixel limits.
- Office-to-PDF requires LibreOffice. Layout, print areas, and fonts can affect the result.
- PDF-to-JPEG/PNG returns a ZIP, even for one page. Output archives are capped at 200 MiB.
- OCR is not an exposed conversion route in this version.

## Storage or SQLite errors

- Ensure the Apache/PHP and worker service accounts can read/write the private storage directory.
- Keep storage and the database outside the Apache document root.
- Ensure both processes point to the same SQLite path and that the storage volume is writable.
- Do not place the SQLite file on a network share or sync folder.
- Start only one conversion worker for this single-machine queue.

## Expired files remain on disk

The worker removes expired files while it is running. If it is stopped, schedule the private CLI cleanup command:

```powershell
.\.venv\Scripts\python.exe -m converter.cleanup
```

Do not expose cleanup as a public HTTP endpoint. Removal errors are written to the worker/CLI log and the affected metadata is retained for a later retry.

## Tests fail to start their local server

The full-stack test requires XAMPP PHP and the project `.venv`. Override paths if needed:

```powershell
$env:DOCUCONVERT_TEST_PHP = 'C:\xampp\php\php.exe'
$env:DOCUCONVERT_TEST_PYTHON = 'C:\path\to\DocuConvert\.venv\Scripts\python.exe'
.\.venv\Scripts\python.exe -m unittest discover -s tests\python -v
```

