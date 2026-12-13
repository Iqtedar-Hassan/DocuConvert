# DocuConvert

DocuConvert is a modular, single-page document conversion application. The browser UI, PHP API, Python conversion worker, SQLite job metadata, and private temporary files are kept in separate areas. It does not create accounts or retain conversion history.

## Architecture

```text
public/                 Apache document root and PHP API entry points
frontend/assets/        Browser CSS and JavaScript ES modules
backend/src/             PHP validation, configuration, and API services
converter/               Python worker, registry, and format processors
config/conversion_matrix.json
                          Shared list of implemented conversion routes
storage/                  Reserved; runtime files default outside the project
database/                 Reserved; SQLite defaults to private runtime storage
tests/                    Python and PHP tests
apache/vhost.conf.example Example XAMPP virtual host configuration
docs/troubleshooting.md   Runtime and setup troubleshooting
```

Only `public/` and the explicitly aliased frontend assets should be web-accessible. Uploaded files, outputs, the SQLite database, and Python/backend source must remain outside Apache's document root. Do not deploy this project with the repository root as the document root.

## Implemented conversion routes

The central [conversion matrix](docs/conversion-matrix.md) is authoritative. Routes are advertised only when their required packages or executables are present.

| Input | Output | Result |
|---|---|---|
| PDF | DOCX, TXT, JPEG, PNG | Text extraction or per-page raster images |
| JPEG, PNG | PDF, alternate image format | Pillow conversion |
| TXT | PDF, DOCX | Paginated PDF or editable Word document |
| DOCX | PDF, TXT, JPEG, PNG | LibreOffice or direct Word text extraction |
| PPTX | PDF, TXT, JPEG, PNG | LibreOffice or direct PowerPoint text extraction |
| XLSX | PDF, TXT, JPEG, PNG | LibreOffice or direct worksheet text extraction |
| DOC, PPT, XLS | DOCX/PPTX/XLSX, PDF, TXT, JPEG, PNG | LibreOffice conversion where installed |

Other combinations are intentionally disabled; the application does not claim that image output is editable. Formatting preservation depends on the source file and LibreOffice. OCR helpers are present, but image-to-editable-text conversion is not yet a supported route.

## Requirements

- XAMPP/Apache and PHP 8.2+ with `PDO_SQLITE`, `fileinfo`, `ZipArchive`, and `proc_open`.
- Python 3.11+ (3.13 is supported by current package releases).
- Python packages listed in `requirements.txt` (`python-pptx` and `openpyxl` are required for the corresponding text routes).
- LibreOffice is optional and enables legacy Office conversion, Office-to-PDF, Office-to-text, and Office page rendering routes.
- Tesseract and `pytesseract` are optional; OCR routes are not currently exposed.

On Windows, XAMPP commonly stores PHP at `C:\xampp\php\php.exe`. The default private storage path is `C:\xampp\private\DocuConvert`; set `DOCUCONVERT_STORAGE_DIR` in both Apache/PHP and the Python worker if your installation differs. Restrict its Windows ACL to the Apache and worker identities.

## Local setup

1. Create a Python environment and install only the dependencies used by the implemented routes:

   ```powershell
   cd C:\xampp\htdocs\DocuConvert
   py -3 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

2. Review and adapt the environment variables in `.env.example`. The application does not load `.env` files automatically; configure the same storage/database paths for PHP and Python. Defaults are suitable when Apache and the worker run as the same user.

3. Configure an Apache virtual host. Merge the `apache/vhost.conf.example` values into XAMPP's `conf\extra\httpd-vhosts.conf`, adjust paths, and restart Apache. Point `DocumentRoot` at `...\DocuConvert\public`; alias `/assets/` to `...\DocuConvert\frontend\assets\`. Add `docuconvert.local` to the Windows hosts file if using the example host name. These are manual machine-level changes and are not applied by this project.

   Start Apache from XAMPP:

   ```powershell
   C:\xampp\apache_start.bat
   ```

4. Ensure PHP upload limits permit the advertised 20 MiB file limit. Typical `php.ini` values are `upload_max_filesize=20M` and `post_max_size=22M`; restart Apache after changing them. The OOXML validator also needs PHP's ZIP extension. In XAMPP's `php.ini`, enable `extension=zip` if available, then restart Apache. The application rejects Office documents if OOXML archive inspection is unavailable. The current XAMPP package includes `C:\xampp\php\ext\php_zip.dll`, but the extension is disabled in the host's current `php.ini`.

   Open the PHP configuration and merge `apache\php.ini-additions.example.ini`:

   ```powershell
   notepad C:\xampp\php\php.ini
   ```

5. Configure the worker environment in the worker terminal, initialize the database, and start the conversion worker:

   ```powershell
   $env:DOCUCONVERT_STORAGE_DIR = 'C:\xampp\private\DocuConvert'
   $env:DOCUCONVERT_DATABASE_PATH = "$env:DOCUCONVERT_STORAGE_DIR\jobs.sqlite"
   $env:DOCUCONVERT_PYTHON = 'C:\xampp\htdocs\DocuConvert\.venv\Scripts\python.exe'
   .\.venv\Scripts\python.exe -m converter.main --init-database
   .\.venv\Scripts\python.exe -m converter.worker
   ```

   Alternatively, run `.\start-worker.bat`. Keep the worker process running while using the application. The API reports a clear error if the worker heartbeat is stale.

6. Open `http://docuconvert.local/`. The page loads its CSS and JavaScript modules from `/assets/`.

For a quick frontend/API development server (not a production server), run:

```powershell
C:\xampp\php\php.exe -S 127.0.0.1:8000 -t public public/router.php
```

Open `http://127.0.0.1:8000/`. Start the Python worker in a second terminal. The PHP server and worker must use the same storage and database environment.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DOCUCONVERT_STORAGE_DIR` | `C:\xampp\private\DocuConvert` on Windows; system temporary directory elsewhere | Private uploads, outputs, and worker files |
| `DOCUCONVERT_DATABASE_PATH` | `<storage>\jobs.sqlite` | Short-lived SQLite job metadata |
| `DOCUCONVERT_PYTHON` | Project `.venv` Python, else `python`/`python3` | Python executable used by PHP for capability checks |
| `DOCUCONVERT_MAX_UPLOAD_BYTES` | 20 MiB | Server-side upload limit |
| `DOCUCONVERT_MAX_PDF_PAGES` | 50 | PDF page limit |
| `DOCUCONVERT_JOB_TTL_SECONDS` | 7200 seconds | Upload/job/output expiry |
| `DOCUCONVERT_LIBREOFFICE_PATH` | Auto-detected from `PATH` | Optional `soffice`/LibreOffice executable |

The conversion worker enforces a 150-second per-job process limit, 20 MiB upload cap, 50-page PDF limit, 30-million-pixel page render limit, 100-million-pixel per-document render budget, image dimension/pixel limits, and 200 MiB result cap. Apache/PHP request limits should be configured consistently.

## API

- `POST /api/upload.php` — multipart upload; validates extension, MIME, signatures, and OOXML archive structure.
- `GET /api/formats.php?source=pdf` — returns currently available routes for a source format.
- `POST /api/convert.php` — queues a conversion using the upload capability token.
- `GET /api/status.php?job_id=...` — checks job state using the `X-Job-Token` header.
- `GET /api/download.php?job_id=...` — securely downloads a completed result using the same header.

Job IDs and access tokens are random; only token hashes are stored. No browser-supplied path is accepted. Cleanup is CLI-only: run `python -m converter.cleanup` on a schedule under the worker's identity. Do not expose cleanup as a public endpoint.

## Tests and checks

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests\python -v
C:\xampp\php\php.exe tests\php\api_tests.php
```

The Python suite starts a local PHP API server and conversion worker for its full-stack tests. Override `DOCUCONVERT_TEST_PHP` and `DOCUCONVERT_TEST_PYTHON` if their executable paths differ. If required Python packages are missing, package-dependent tests skip and route discovery returns unavailable routes.

For setup and runtime fixes, see the [troubleshooting guide](docs/troubleshooting.md).

## Known limitations

- Only routes in the matrix are supported; there is no generic conversion fallback.
- Office conversion routes require LibreOffice and are unavailable until the executable is installed and discoverable.
- PDF-to-DOCX extracts searchable text; it does not reconstruct exact layout, fonts, or images.
- DOCX/PPTX/XLSX-to-text extraction is structured text, not a formatting-preserving reconstruction.
- OCR is optional infrastructure only and is not exposed as an editable output route.
- PDF-to-image outputs always download as a ZIP, including one-page PDFs.
- Jobs are temporary and intended for a single-machine installation; this is not a horizontally scaled job queue.
- Windows filesystem permissions and Apache environment variables must be configured for the service identities used on the host.

## Deployment preparation

- Use an Apache virtual host whose only document root is `public/`.
- Alias only `frontend/assets/`; do not serve repository root, backend, converter, database, or storage.
- Run Apache and the worker with restricted, matching access to private storage.
- Install optional system tools only when enabling their routes.
- Use HTTPS for production and set server-level request/time limits.
- Schedule CLI cleanup and verify it removes expired uploads/results without touching active jobs.
- Validate all enabled conversion routes with representative documents on the actual host before advertising them.
- Do not describe deployment or untested routes as verified.
