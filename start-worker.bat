@echo off
setlocal
cd /d "%~dp0"

if not defined DOCUCONVERT_STORAGE_DIR set "DOCUCONVERT_STORAGE_DIR=C:\xampp\private\DocuConvert"
if not defined DOCUCONVERT_DATABASE_PATH set "DOCUCONVERT_DATABASE_PATH=%DOCUCONVERT_STORAGE_DIR%\jobs.sqlite"

if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m converter.worker
) else (
  echo [DocuConvert] Project virtual environment not found.
  echo Create it with: py -3 -m venv .venv
  exit /b 1
)
