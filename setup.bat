@echo off
setlocal enabledelayedexpansion
title MP Police FIR Automation Setup

echo ====================================================
echo MP Police FIR Automation Setup
echo ====================================================
echo.

:: 1. Check Python
echo 🔍 Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python is not installed.
    echo Please download and install Python 3.8+ from:
    echo https://python.org
    echo.
    pause
    exit /b 1
)
echo ✓ Python detected.
echo.

:: 2. Create Virtual Environment
echo 📦 Creating virtual environment (.venv)...
if not exist .venv (
    python -m venv .venv
    echo ✓ Virtual environment created.
) else (
    echo ✓ Virtual environment already exists.
)
echo.

:: 3. Activate Virtual Environment and Upgrade Pip
echo 🔌 Activating virtual environment...
call .venv\Scripts\activate
echo.
echo 🚀 Upgrading pip...
python -m pip install --upgrade pip
echo.

:: 4. Install Requirements
echo 📥 Installing project requirements...
if exist extracter-link\requirements.txt (
    echo - Installing scraper requirements...
    pip install -r extracter-link\requirements.txt
)
if exist Automation-PDF\requirements.txt (
    echo - Installing PDF pipeline requirements...
    pip install -r Automation-PDF\requirements.txt
)
echo.

:: 5. Install Playwright and Chromium
echo 🎭 Installing Playwright and Chromium browser...
pip install playwright
python -m playwright install chromium
echo.

:: 6. Create Directories
echo 📂 Creating required folders...
for %%d in (logs output archive input) do (
    if not exist %%d (
        mkdir %%d
        echo   - Created folder: %%d
    )
)
if not exist Automation-PDF\temp_pdfs (
    mkdir Automation-PDF\temp_pdfs
    echo   - Created folder: Automation-PDF\temp_pdfs
)
if not exist extracter-link\.chrome-profile (
    mkdir extracter-link\.chrome-profile
    echo   - Created folder: extracter-link\.chrome-profile
)
echo ✓ Folders setup complete.
echo.

:: 7. Create input/links.txt if missing
if not exist input\links.txt (
    type nul > input\links.txt
    echo ✓ Created empty input\links.txt
)

:: 8. Create default config.json for scraper if missing
if not exist config.json (
    echo { "start_date": "2026-06-01", "end_date": "2026-06-30", "district": "Bhopal" } > config.json
    echo ✓ Created default config.json
)

:: 9. Detect Tesseract
echo 🔍 Detecting Tesseract OCR...
set "TESS_FOUND=0"
where tesseract >nul 2>&1
if %errorlevel% equ 0 (
    set "TESS_FOUND=1"
) else (
    for %%p in ("C:\Program Files\Tesseract-OCR\tesseract.exe" "C:\Program Files (x86)\Tesseract-OCR\tesseract.exe") do (
        if exist %%p (
            set "TESS_FOUND=1"
        )
    )
)

if "!TESS_FOUND!"=="1" (
    echo ✓ Tesseract detected
) else (
    echo ⚠ Tesseract not found
    echo Please install Tesseract OCR for Windows from:
    echo https://github.com/UB-Mannheim/tesseract/wiki
    echo The project will still run, but OCR features will not work until Tesseract is installed.
)
echo.

:: 10. Dependency Check & Summary
echo ====================================================
echo 📋 RUNNING DEPENDENCY CHECK
echo ====================================================

python --version >nul 2>&1
if %errorlevel% equ 0 (echo ✓ Python           : PASS) else (echo ✗ Python           : FAIL)

python -c "import playwright" >nul 2>&1
if %errorlevel% equ 0 (echo ✓ Playwright       : PASS) else (echo ✗ Playwright       : FAIL)

python -c "import fitz, pdfplumber, pandas, openpyxl, PIL" >nul 2>&1
if %errorlevel% equ 0 (echo ✓ PDF Libraries    : PASS) else (echo ✗ PDF Libraries    : FAIL)

if "!TESS_FOUND!"=="1" (echo ✓ Tesseract        : PASS) else (echo ⚠ Tesseract        : WARNING - OCR disabled)

if exist logs (echo ✓ logs folder       : PASS) else (echo ✗ logs folder       : FAIL)
if exist output (echo ✓ output folder     : PASS) else (echo ✗ output folder     : FAIL)
if exist input (echo ✓ input folder      : PASS) else (echo ✗ input folder      : FAIL)
if exist Automation-PDF\temp_pdfs (echo ✓ temp_pdfs folder   : PASS) else (echo ✗ temp_pdfs folder   : FAIL)
if exist config.json (echo ✓ config.json       : PASS) else (echo ✗ config.json       : FAIL)

echo.
echo ====================================================
echo SETUP COMPLETE
echo ====================================================
echo.
echo You can now run the scraper:
echo    python extracter-link\scraper.py --run-pdf
echo.
echo Or run parts of the pipeline manually:
echo    python extracter-link\scraper.py
echo    python Automation-PDF\main.py
echo.
echo ====================================================
pause
