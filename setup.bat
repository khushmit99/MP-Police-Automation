@echo off
setlocal enabledelayedexpansion

:: ============================================================
:: MP Police FIR Automation — Setup Script
:: ============================================================
:: Resolves all paths relative to the directory that contains
:: this batch file (%~dp0), so it works regardless of where
:: the user runs it from.
:: ============================================================

:: Resolve the repository root to THIS file's directory
set "REPO_DIR=%~dp0"
:: Strip trailing backslash (present in %~dp0)
if "%REPO_DIR:~-1%"=="\" set "REPO_DIR=%REPO_DIR:~0,-1%"

title MP Police FIR Automation Setup
cd /d "%REPO_DIR%"

echo.
echo ====================================================
echo  MP Police FIR Automation - Setup
echo ====================================================
echo  Repository: %REPO_DIR%
echo ====================================================
echo.

:: ============================================================
:: 1. Detect Python
:: ============================================================
echo [1/9] Checking Python...
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo  ERROR: Python is not installed or not found in PATH.
    echo.
    echo  Please install Python 3.11 or 3.12 from:
    echo     https://www.python.org/downloads/
    echo.
    echo  IMPORTANT: During installation, check "Add Python to PATH".
    echo.
    pause
    exit /b 1
)

:: ============================================================
:: 2. Check Python version  (require 3.10-3.13; warn on 3.14+)
:: ============================================================
echo [2/9] Checking Python version...
for /f "tokens=2 delims= " %%v in ('python --version 2^>^&1') do set "PY_VER=%%v"
echo      Detected: Python %PY_VER%

:: Extract major.minor
for /f "tokens=1,2 delims=." %%a in ("%PY_VER%") do (
    set "PY_MAJOR=%%a"
    set "PY_MINOR=%%b"
)

if "%PY_MAJOR%"=="2" (
    echo.
    echo  ERROR: Python 2 is not supported.
    echo  Please install Python 3.11 or 3.12.
    echo.
    pause
    exit /b 1
)

if %PY_MINOR% LSS 10 (
    echo.
    echo  ERROR: Python %PY_VER% is too old.
    echo  Minimum required: Python 3.10
    echo  Recommended: Python 3.11 or 3.12
    echo.
    pause
    exit /b 1
)

if %PY_MINOR% GTR 13 (
    echo.
    echo  WARNING: Python %PY_VER% is newer than the tested range.
    echo  Recommended: Python 3.11 or 3.12
    echo  Some binary packages (pandas, numpy) may require source
    echo  compilation on Python 3.14+. If installation fails,
    echo  switch to Python 3.11 or 3.12.
    echo.
)
echo      Python version: OK

:: ============================================================
:: 3. Create virtual environment
:: ============================================================
echo.
echo [3/9] Setting up virtual environment (.venv)...
if not exist "%REPO_DIR%\.venv" (
    python -m venv "%REPO_DIR%\.venv"
    if %errorlevel% neq 0 (
        echo.
        echo  ERROR: Failed to create virtual environment.
        echo  Try: python -m pip install --upgrade pip setuptools
        echo.
        pause
        exit /b 1
    )
    echo      Created: %REPO_DIR%\.venv
) else (
    echo      Reusing existing: %REPO_DIR%\.venv
)

:: ============================================================
:: 4. Activate venv + upgrade pip
:: ============================================================
echo.
echo [4/9] Activating virtual environment...
call "%REPO_DIR%\.venv\Scripts\activate.bat"
if %errorlevel% neq 0 (
    echo.
    echo  ERROR: Could not activate virtual environment.
    echo  Delete .venv and run setup again.
    echo.
    pause
    exit /b 1
)
echo      Active Python: 
python --version

echo      Upgrading pip...
python -m pip install --upgrade pip --quiet
echo      pip upgraded.

:: ============================================================
:: 5. Install dependencies
:: ============================================================
echo.
echo [5/9] Installing dependencies...

if exist "%REPO_DIR%\extracter-link\requirements.txt" (
    echo      Installing scraper dependencies...
    python -m pip install -r "%REPO_DIR%\extracter-link\requirements.txt"
    if %errorlevel% neq 0 (
        echo.
        echo  ERROR: Failed to install scraper requirements.
        echo  Check extracter-link\requirements.txt and your internet connection.
        echo.
        pause
        exit /b 1
    )
    echo      Scraper dependencies: OK
)

if exist "%REPO_DIR%\Automation-PDF\requirements.txt" (
    echo      Installing PDF pipeline dependencies...
    python -m pip install -r "%REPO_DIR%\Automation-PDF\requirements.txt"
    if %errorlevel% neq 0 (
        echo.
        echo  ERROR: Failed to install PDF pipeline requirements.
        echo  Check Automation-PDF\requirements.txt and your internet connection.
        echo.
        pause
        exit /b 1
    )
    echo      PDF pipeline dependencies: OK
)

:: ============================================================
:: 6. Install Playwright and download Chromium browser
:: ============================================================
echo.
echo [6/9] Installing Playwright browser (Chromium)...
python -m pip install playwright --quiet
if %errorlevel% neq 0 (
    echo.
    echo  ERROR: playwright package installation failed.
    pause
    exit /b 1
)
python -m playwright install chromium
if %errorlevel% neq 0 (
    echo.
    echo  ERROR: Playwright browser download failed.
    echo  Check your internet connection and try again.
    pause
    exit /b 1
)
echo      Playwright/Chromium: OK

:: ============================================================
:: 7. Create runtime folders (via paths.py — single source of truth)
:: ============================================================
echo.
echo [7/9] Creating runtime folders...
python -c "
import sys
sys.path.insert(0, r'%REPO_DIR%')
from paths import ensure_directories, LINKS_FILE
ensure_directories()
# create empty links.txt if it does not exist
if not LINKS_FILE.exists():
    LINKS_FILE.touch()
print('  Runtime folders ready.')
print('  LINKS_FILE:', LINKS_FILE)
"
if %errorlevel% neq 0 (
    echo.
    echo  ERROR: Could not create runtime folders via paths.py.
    pause
    exit /b 1
)

:: Ensure chrome profile dir exists for scraper
if not exist "%REPO_DIR%\extracter-link\.chrome-profile" (
    mkdir "%REPO_DIR%\extracter-link\.chrome-profile"
    echo      Created: extracter-link\.chrome-profile
)

:: ============================================================
:: 8. Create default config.json if missing
:: ============================================================
echo.
echo [8/9] Checking config.json...
if not exist "%REPO_DIR%\config.json" (
    echo {> "%REPO_DIR%\config.json"
    echo   "start_date": "2026-01-01",>> "%REPO_DIR%\config.json"
    echo   "end_date": "2026-01-31",>> "%REPO_DIR%\config.json"
    echo   "district": "Bhopal">> "%REPO_DIR%\config.json"
    echo }>> "%REPO_DIR%\config.json"
    echo      Created default config.json
) else (
    echo      config.json exists: OK
)

:: ============================================================
:: 9. Detect Tesseract OCR (optional — OCR fallback only)
:: ============================================================
echo.
echo [9/9] Checking Tesseract OCR (optional)...
set "TESS_FOUND=0"
where tesseract >nul 2>&1
if %errorlevel% equ 0 (
    set "TESS_FOUND=1"
) else (
    for %%p in (
        "C:\Program Files\Tesseract-OCR\tesseract.exe"
        "C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"
    ) do (
        if exist %%p set "TESS_FOUND=1"
    )
)
if "!TESS_FOUND!"=="1" (
    echo      Tesseract: FOUND
) else (
    echo      Tesseract: NOT FOUND (OCR features will use fallback)
    echo      To enable OCR, install Tesseract from:
    echo         https://github.com/UB-Mannheim/tesseract/wiki
)

:: ============================================================
:: Dependency verification summary
:: ============================================================
echo.
echo ====================================================
echo  DEPENDENCY VERIFICATION
echo ====================================================

python -c "import playwright; print('  Playwright        : OK')" 2>nul || echo  Playwright        : FAIL - run setup again
python -c "import fitz; print('  PyMuPDF           : OK')" 2>nul || echo  PyMuPDF           : FAIL
python -c "import pdfplumber; print('  pdfplumber        : OK')" 2>nul || echo  pdfplumber        : FAIL
python -c "import pandas; print('  pandas            : OK')" 2>nul || echo  pandas            : FAIL
python -c "import openpyxl; print('  openpyxl          : OK')" 2>nul || echo  openpyxl          : FAIL
python -c "import PIL; print('  Pillow            : OK')" 2>nul || echo  Pillow            : FAIL

:: Verify paths.py import
python -c "
import sys; sys.path.insert(0, r'%REPO_DIR%')
from paths import (INPUT_DIR, OUTPUT_DIR, PDF_DIR, LOG_DIR, TEMP_DIR,
                   PROGRESS_DIR, EXCEL_OUTPUT_FILE, LINKS_FILE)
assert INPUT_DIR.exists(),   'input/ missing'
assert OUTPUT_DIR.exists(),  'output/ missing'
assert PDF_DIR.exists(),     'output/PDFs/ missing'
assert LOG_DIR.exists(),     'output/logs/ missing'
assert TEMP_DIR.exists(),    'temp/ missing'
assert PROGRESS_DIR.exists(),'progress/ missing'
print('  Runtime paths     : OK')
print('    Input    :', INPUT_DIR)
print('    Output   :', OUTPUT_DIR)
print('    PDFs     :', PDF_DIR)
print('    Logs     :', LOG_DIR)
print('    Temp     :', TEMP_DIR)
print('    Progress :', PROGRESS_DIR)
print('    Excel    :', EXCEL_OUTPUT_FILE)
" 2>nul || echo  Runtime paths     : FAIL

if "!TESS_FOUND!"=="1" (
    echo   Tesseract         : OK
) else (
    echo   Tesseract         : WARNING - OCR fallback only
)

echo.
echo ====================================================
echo  SETUP COMPLETE
echo ====================================================
echo.
echo  The .venv is at: %REPO_DIR%\.venv
echo.
echo  To run the full pipeline (scraper + PDF):
echo     python extracter-link\scraper.py --run-pdf
echo.
echo  To run stages separately:
echo     python extracter-link\scraper.py       (scrape FIR links only)
echo     python Automation-PDF\main.py          (process links to Excel)
echo.
echo  NOTE: Always run from the repository root:
echo     %REPO_DIR%
echo.
echo ====================================================
pause
