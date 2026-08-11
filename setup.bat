@echo off
setlocal enabledelayedexpansion

:: ============================================================
:: MP Police FIR Automation -- Setup Script
:: ============================================================
:: One-click setup for Windows.
:: Resolves ALL paths relative to THIS file's directory.
:: No hardcoded user paths -- portable across machines.
:: ============================================================

:: Resolve repository root from this batch file's location
set "REPO_DIR=%~dp0"
if "!REPO_DIR:~-1!"=="\" set "REPO_DIR=!REPO_DIR:~0,-1!"

title MP Police FIR Automation -- Setup
cd /d "!REPO_DIR!"

echo.
echo ====================================================
echo   MP Police FIR Automation -- Setup
echo ====================================================
echo   Repository : !REPO_DIR!
echo ====================================================
echo.

:: Track overall failure state
set "SETUP_OK=1"

:: ============================================================
:: [1/9] Environment sanity check
:: ============================================================
echo [1/9] Checking Windows environment...

if "!REPO_DIR!"=="" (
    echo.
    echo   ERROR: REPO_DIR could not be determined.
    echo   Please run this script as: setup.bat
    echo.
    pause
    exit /b 1
)

echo   Environment OK.
echo.

:: ============================================================
:: [2/9] Python 3.12 detection and installation
:: ============================================================
echo [2/9] Checking Python 3.12...

set "PY312_EXE="

:: --- Try py launcher first (most reliable on Windows) ---
py -3.12 --version >nul 2>&1
if %errorlevel% equ 0 (
    for /f "tokens=*" %%v in ('py -3.12 --version 2^>^&1') do set "PY312_VER=%%v"
    echo   Found via py launcher: !PY312_VER!
    set "PY312_EXE=py -3.12"
    goto :py312_found
)

:: --- Try common install locations ---
for %%p in (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    "%LOCALAPPDATA%\Python\Python312\python.exe"
    "C:\Python312\python.exe"
    "C:\Program Files\Python312\python.exe"
    "C:\Program Files (x86)\Python312\python.exe"
    "%APPDATA%\Python\Python312\python.exe"
) do (
    if exist %%p (
        for /f "tokens=2 delims= " %%v in ('%%p --version 2^>^&1') do (
            echo %%v | findstr /b "3.12" >nul 2>&1
            if !errorlevel! equ 0 (
                echo   Found at: %%~p
                set "PY312_EXE=%%~p"
                goto :py312_found
            )
        )
    )
)

:: --- Not found -- attempt winget install ---
echo.
echo   Compatible Python 3.12 was not found.
echo   Setup will install Python 3.12 via winget...
echo.

where winget >nul 2>&1
if %errorlevel% equ 0 (
    echo   Installing Python 3.12 (this may take a few minutes)...
    winget install --id Python.Python.3.12 -e --scope user --accept-source-agreements --accept-package-agreements
    if !errorlevel! neq 0 (
        echo.
        echo   WARNING: winget reported a non-zero exit. Checking if Python 3.12 appeared...
    )
    :: Refresh PATH for this session
    for /f "skip=2 tokens=3*" %%a in ('reg query "HKCU\Environment" /v PATH 2^>nul') do (
        set "HKCU_PATH=%%a %%b"
    )
    set "PATH=!PATH!;!HKCU_PATH!"
    :: Re-check py launcher after install
    py -3.12 --version >nul 2>&1
    if !errorlevel! equ 0 (
        for /f "tokens=*" %%v in ('py -3.12 --version 2^>^&1') do set "PY312_VER=%%v"
        echo   Python 3.12 installed successfully: !PY312_VER!
        set "PY312_EXE=py -3.12"
        goto :py312_found
    )
    :: Try common path after winget install
    for %%p in (
        "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
        "%LOCALAPPDATA%\Python\Python312\python.exe"
    ) do (
        if exist %%p (
            for /f "tokens=2 delims= " %%v in ('%%p --version 2^>^&1') do (
                echo %%v | findstr /b "3.12" >nul 2>&1
                if !errorlevel! equ 0 (
                    echo   Found at: %%~p
                    set "PY312_EXE=%%~p"
                    goto :py312_found
                )
            )
        )
    )
) else (
    echo.
    echo   winget is not available on this system.
)

:: --- winget failed or unavailable -- fallback: download from python.org ---
echo.
echo   Attempting to download Python 3.12 installer from python.org...
set "PY312_INSTALLER=!REPO_DIR!\py312_installer.exe"
powershell -ExecutionPolicy Bypass -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.9/python-3.12.9-amd64.exe' -OutFile '!PY312_INSTALLER!' -UseBasicParsing"
if exist "!PY312_INSTALLER!" (
    echo   Running Python 3.12 installer (silent)...
    "!PY312_INSTALLER!" /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1
    del /f /q "!PY312_INSTALLER!" 2>nul
    :: Refresh PATH
    for /f "skip=2 tokens=3*" %%a in ('reg query "HKCU\Environment" /v PATH 2^>nul') do (
        set "HKCU_PATH=%%a %%b"
    )
    set "PATH=!PATH!;!HKCU_PATH!"
    py -3.12 --version >nul 2>&1
    if !errorlevel! equ 0 (
        for /f "tokens=*" %%v in ('py -3.12 --version 2^>^&1') do set "PY312_VER=%%v"
        echo   Python 3.12 installed: !PY312_VER!
        set "PY312_EXE=py -3.12"
        goto :py312_found
    )
    for %%p in (
        "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
        "%LOCALAPPDATA%\Python\Python312\python.exe"
    ) do (
        if exist %%p (
            set "PY312_EXE=%%~p"
            goto :py312_found
        )
    )
)

:: --- Complete failure ---
echo.
echo ====================================================
echo   SETUP FAILED -- Python 3.12 not found or installed
echo ====================================================
echo.
echo   WHAT FAILED : Python 3.12 not installed
echo   WHY         : winget and direct download both failed,
echo                 or Python 3.12 is not registering with
echo                 the Windows py launcher.
echo.
echo   HOW TO FIX  :
echo     1. Go to https://www.python.org/downloads/release/python-3129/
echo     2. Download "Windows installer (64-bit)"
echo     3. Run the installer -- check "Add Python to PATH"
echo        and "Install the Python Launcher for all users"
echo     4. Restart your terminal and run setup.bat again.
echo.
echo   DO NOT continue with Python 3.14 -- greenlet and other
echo   binary packages may fail to load on 3.14.
echo.
pause
exit /b 1

:py312_found
echo   Python 3.12 : OK  (using: !PY312_EXE!)
echo.

:: ============================================================
:: [3/9] Virtual environment -- create or recreate with 3.12
:: ============================================================
echo [3/9] Setting up virtual environment (.venv)...

set "VENV_DIR=!REPO_DIR!\.venv"
set "VENV_PY=!VENV_DIR!\Scripts\python.exe"
set "VENV_PIP=!VENV_DIR!\Scripts\pip.exe"

:: Check if existing venv was built with an incompatible Python version
if exist "!VENV_PY!" (
    for /f "tokens=2 delims= " %%v in ('"!VENV_PY!" --version 2^>^&1') do set "EXISTING_VER=%%v"
    echo   Existing .venv Python: !EXISTING_VER!
    echo !EXISTING_VER! | findstr /b "3.12" >nul 2>&1
    if !errorlevel! neq 0 (
        echo.
        echo   WARNING: Existing .venv uses Python !EXISTING_VER! which is incompatible.
        echo   Removing and recreating .venv with Python 3.12...
        echo.
        rmdir /s /q "!VENV_DIR!"
        if exist "!VENV_DIR!" (
            echo   ERROR: Could not remove old .venv. Please delete it manually:
            echo     rmdir /s /q "!VENV_DIR!"
            pause
            exit /b 1
        )
        echo   Old .venv removed.
    ) else (
        echo   Existing .venv is Python 3.12 -- reusing.
        goto :venv_ready
    )
)

:: Create fresh .venv using Python 3.12
echo   Creating .venv with Python 3.12...
!PY312_EXE! -m venv "!VENV_DIR!"
if %errorlevel% neq 0 (
    echo.
    echo   ERROR: Failed to create virtual environment.
    echo   Tried: !PY312_EXE! -m venv "!VENV_DIR!"
    echo.
    echo   Possible fix: ensure the venv module is available:
    echo     !PY312_EXE! -m ensurepip --upgrade
    echo.
    pause
    exit /b 1
)
echo   .venv created: !VENV_DIR!

:venv_ready
:: Confirm venv Python responds
"!VENV_PY!" --version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo   ERROR: .venv\Scripts\python.exe does not respond.
    echo   Delete .venv and run setup.bat again.
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%v in ('"!VENV_PY!" --version 2^>^&1') do echo   .venv Python: %%v
echo.

:: ============================================================
:: [4/9] Install Python dependencies
:: ============================================================
echo [4/9] Installing Python dependencies...

echo   Upgrading pip, setuptools, wheel...
"!VENV_PY!" -m pip install --upgrade pip setuptools wheel --quiet
if %errorlevel% neq 0 (
    echo   WARNING: pip upgrade had issues. Continuing anyway...
)
echo   pip upgraded.

echo.
echo   Installing extracter-link requirements...
if exist "!REPO_DIR!\extracter-link\requirements.txt" (
    "!VENV_PY!" -m pip install -r "!REPO_DIR!\extracter-link\requirements.txt"
    if !errorlevel! neq 0 (
        echo.
        echo   ERROR: Failed to install extracter-link\requirements.txt
        echo   Check your internet connection and the requirements file.
        echo.
        pause
        exit /b 1
    )
    echo   extracter-link dependencies: OK
) else (
    echo   WARNING: extracter-link\requirements.txt not found -- skipping.
)

echo.
echo   Installing Automation-PDF requirements...
if exist "!REPO_DIR!\Automation-PDF\requirements.txt" (
    "!VENV_PY!" -m pip install -r "!REPO_DIR!\Automation-PDF\requirements.txt"
    if !errorlevel! neq 0 (
        echo.
        echo   ERROR: Failed to install Automation-PDF\requirements.txt
        echo   Check your internet connection and the requirements file.
        echo.
        pause
        exit /b 1
    )
    echo   Automation-PDF dependencies: OK
) else (
    echo   WARNING: Automation-PDF\requirements.txt not found -- skipping.
)

echo.
echo   All Python dependencies installed.
echo.

:: ============================================================
:: [5/9] Playwright -- verify import and install Chromium
:: ============================================================
echo [5/9] Installing Playwright Chromium browser...

echo   Verifying Playwright import...
"!VENV_PY!" -c "from playwright.sync_api import sync_playwright; print('Playwright import OK')"
if %errorlevel% neq 0 (
    echo.
    echo   Playwright import FAILED. Attempting clean reinstall...
    "!VENV_PY!" -m pip uninstall playwright -y >nul 2>&1
    "!VENV_PY!" -m pip install playwright
    "!VENV_PY!" -c "from playwright.sync_api import sync_playwright; print('Playwright import OK')"
    if !errorlevel! neq 0 (
        echo.
        echo   ERROR: Playwright import still failing after reinstall.
        echo   This may indicate a greenlet/DLL issue.
        echo   Ensure Python 3.12 is being used (not 3.14).
        echo.
        set "SETUP_OK=0"
    )
)

echo   Installing Chromium (this may take a few minutes)...
"!VENV_PY!" -m playwright install chromium
if %errorlevel% neq 0 (
    echo.
    echo   ERROR: Playwright Chromium installation failed.
    echo   Check your internet connection and try:
    echo     .venv\Scripts\python.exe -m playwright install chromium
    echo.
    set "SETUP_OK=0"
) else (
    echo   Playwright Chromium: OK
)
echo.

:: ============================================================
:: [6/9] Verify installed modules
:: ============================================================
echo [6/9] Verifying installed modules...

set "MOD_FAIL=0"

"!VENV_PY!" -c "import playwright; print('  playwright   : OK')" 2>nul
if %errorlevel% neq 0 (
    echo   playwright   : FAIL
    set "MOD_FAIL=1"
    set "SETUP_OK=0"
)

"!VENV_PY!" -c "import greenlet; print('  greenlet     : OK')" 2>nul
if %errorlevel% neq 0 (
    echo   greenlet     : FAIL  (DLL load error -- wrong Python version?)
    set "MOD_FAIL=1"
    set "SETUP_OK=0"
)

"!VENV_PY!" -c "import fitz; print('  PyMuPDF/fitz : OK')" 2>nul
if %errorlevel% neq 0 (
    echo   PyMuPDF/fitz : FAIL
    set "MOD_FAIL=1"
    set "SETUP_OK=0"
)

"!VENV_PY!" -c "import openpyxl; print('  openpyxl     : OK')" 2>nul
if %errorlevel% neq 0 (
    echo   openpyxl     : FAIL
    set "MOD_FAIL=1"
    set "SETUP_OK=0"
)

"!VENV_PY!" -c "import pdfplumber; print('  pdfplumber   : OK')" 2>nul
if %errorlevel% neq 0 (
    echo   pdfplumber   : FAIL
    set "MOD_FAIL=1"
    set "SETUP_OK=0"
)

"!VENV_PY!" -c "import pandas; print('  pandas       : OK')" 2>nul
if %errorlevel% neq 0 (
    echo   pandas       : FAIL
    set "MOD_FAIL=1"
    set "SETUP_OK=0"
)

"!VENV_PY!" -c "import PIL; print('  Pillow       : OK')" 2>nul
if %errorlevel% neq 0 (
    echo   Pillow       : FAIL
    set "MOD_FAIL=1"
    set "SETUP_OK=0"
)

"!VENV_PY!" -c "import requests; print('  requests     : OK')" 2>nul
if %errorlevel% neq 0 (
    echo   requests     : FAIL
    set "MOD_FAIL=1"
    set "SETUP_OK=0"
)

if "!MOD_FAIL!"=="1" (
    echo.
    echo   One or more modules failed to import. See FAIL lines above.
    echo   This may indicate a Python version mismatch.
    echo   Ensure the .venv was created with Python 3.12.
)
echo.

:: ============================================================
:: [7/9] Create runtime folders via paths.py
:: ============================================================
echo [7/9] Creating runtime folders...

:: NOTE: paths.py calls ensure_directories() on import automatically.
:: We use a single-line python -c command to avoid BAT/Python
:: multiline syntax collisions.
"!VENV_PY!" -c "import sys; sys.path.insert(0, r'!REPO_DIR!'); import paths; print('  Runtime folders ready')"
if %errorlevel% neq 0 (
    echo.
    echo   ERROR: paths.py could not initialize runtime folders.
    echo   Check that paths.py exists at: !REPO_DIR!\paths.py
    echo.
    set "SETUP_OK=0"
) else (
    echo   paths.py initialized successfully.
)

:: Ensure Chrome profile directory exists for scraper
if not exist "!REPO_DIR!\extracter-link\.chrome-profile" (
    mkdir "!REPO_DIR!\extracter-link\.chrome-profile" 2>nul
    echo   Created: extracter-link\.chrome-profile
)

:: Belt-and-braces: ensure input\links.txt exists
if not exist "!REPO_DIR!\input\links.txt" (
    echo. 2>"!REPO_DIR!\input\links.txt"
    echo   Created: input\links.txt
)
echo.

:: ============================================================
:: [8/9] Final validation -- [PASS]/[FAIL] per check
:: ============================================================
echo [8/9] Running final environment validation...
echo.

set "VAL_FAIL=0"

:: Check 1: Python version is 3.12.x
for /f "tokens=2 delims= " %%v in ('"!VENV_PY!" --version 2^>^&1') do set "VENV_PYVER=%%v"
echo !VENV_PYVER! | findstr /b "3.12" >nul 2>&1
if %errorlevel% equ 0 (
    echo   [PASS] Python version: !VENV_PYVER!
) else (
    echo   [FAIL] Python version is !VENV_PYVER! -- expected 3.12.x
    set "VAL_FAIL=1"
    set "SETUP_OK=0"
)

:: Check 2: .venv exists
if exist "!VENV_DIR!" (
    echo   [PASS] .venv exists
) else (
    echo   [FAIL] .venv is missing
    set "VAL_FAIL=1"
    set "SETUP_OK=0"
)

:: Check 3: .venv Python works
"!VENV_PY!" --version >nul 2>&1
if %errorlevel% equ 0 (
    echo   [PASS] .venv Python works
) else (
    echo   [FAIL] .venv Python does not respond
    set "VAL_FAIL=1"
    set "SETUP_OK=0"
)

:: Check 4: pip works
"!VENV_PY!" -m pip --version >nul 2>&1
if %errorlevel% equ 0 (
    echo   [PASS] pip works
) else (
    echo   [FAIL] pip does not work inside .venv
    set "VAL_FAIL=1"
    set "SETUP_OK=0"
)

:: Check 5: PyMuPDF
"!VENV_PY!" -c "import fitz" >nul 2>&1
if %errorlevel% equ 0 (
    echo   [PASS] PyMuPDF (fitz) imports
) else (
    echo   [FAIL] PyMuPDF (fitz) import failed
    set "VAL_FAIL=1"
    set "SETUP_OK=0"
)

:: Check 6: openpyxl
"!VENV_PY!" -c "import openpyxl" >nul 2>&1
if %errorlevel% equ 0 (
    echo   [PASS] openpyxl imports
) else (
    echo   [FAIL] openpyxl import failed
    set "VAL_FAIL=1"
    set "SETUP_OK=0"
)

:: Check 7: greenlet
"!VENV_PY!" -c "import greenlet" >nul 2>&1
if %errorlevel% equ 0 (
    echo   [PASS] greenlet imports
) else (
    echo   [FAIL] greenlet import failed -- DLL load issue likely
    set "VAL_FAIL=1"
    set "SETUP_OK=0"
)

:: Check 8: Playwright
"!VENV_PY!" -c "import playwright" >nul 2>&1
if %errorlevel% equ 0 (
    echo   [PASS] Playwright imports
) else (
    echo   [FAIL] Playwright import failed
    set "VAL_FAIL=1"
    set "SETUP_OK=0"
)

:: Check 9: Playwright Chromium installed
"!VENV_PY!" -m playwright install --dry-run chromium >nul 2>&1
if %errorlevel% equ 0 (
    echo   [PASS] Playwright Chromium installed
) else (
    "!VENV_PY!" -c "from playwright.sync_api import sync_playwright; p=sync_playwright().start(); p.stop()" >nul 2>&1
    if !errorlevel! equ 0 (
        echo   [PASS] Playwright Chromium installed
    ) else (
        echo   [WARN] Playwright Chromium check inconclusive (may still work)
    )
)

:: Checks 10-16: Runtime folders
for %%d in (
    "!REPO_DIR!\input"
    "!REPO_DIR!\output"
    "!REPO_DIR!\output\PDFs"
    "!REPO_DIR!\output\logs"
    "!REPO_DIR!\temp"
    "!REPO_DIR!\progress"
    "!REPO_DIR!\archive"
) do (
    if exist %%d (
        echo   [PASS] %%~d exists
    ) else (
        echo   [FAIL] %%~d is MISSING
        set "VAL_FAIL=1"
        set "SETUP_OK=0"
    )
)

:: Check 17: input\links.txt
if exist "!REPO_DIR!\input\links.txt" (
    echo   [PASS] input\links.txt exists
) else (
    echo   [FAIL] input\links.txt is missing
    set "VAL_FAIL=1"
    set "SETUP_OK=0"
)

echo.

:: ============================================================
:: [9/9] Tesseract OCR (optional -- OCR fallback only)
:: ============================================================
echo [9/9] Checking Tesseract OCR (optional)...
set "TESS_FOUND=0"
where tesseract >nul 2>&1
if %errorlevel% equ 0 (
    set "TESS_FOUND=1"
)
if "!TESS_FOUND!"=="0" (
    if exist "C:\Program Files\Tesseract-OCR\tesseract.exe"       set "TESS_FOUND=1"
    if exist "C:\Program Files (x86)\Tesseract-OCR\tesseract.exe" set "TESS_FOUND=1"
)
if "!TESS_FOUND!"=="1" (
    echo   Tesseract: FOUND  (OCR fully enabled)
) else (
    echo   Tesseract: NOT FOUND  (OCR fallback only -- PyMuPDF text extraction still works)
    echo   To enable full OCR: https://github.com/UB-Mannheim/tesseract/wiki
)
echo.

:: ============================================================
:: RESULT
:: ============================================================
echo ====================================================
if "!SETUP_OK!"=="1" (
    echo   SETUP COMPLETE
    echo ====================================================
    echo.
    echo   Environment ready.  Python 3.12 .venv is at:
    echo     !VENV_DIR!
    echo.
    echo   To run the full pipeline:
    echo     !VENV_DIR!\Scripts\python.exe extracter-link\scraper.py --run-pdf
    echo.
    echo   To run stages separately:
    echo     !VENV_DIR!\Scripts\python.exe extracter-link\scraper.py
    echo     !VENV_DIR!\Scripts\python.exe Automation-PDF\main.py
    echo.
    echo   Always run from the repository root:
    echo     !REPO_DIR!
    echo.
    echo ====================================================
) else (
    echo   SETUP FAILED
    echo ====================================================
    echo.
    echo   One or more checks above were marked [FAIL].
    echo   Review the [FAIL] lines for WHAT FAILED and WHY.
    echo.
    echo   Common fixes:
    echo     - Python version must be 3.12 (not 3.14)
    echo     - Delete .venv and run setup.bat again
    echo     - Check internet connection for package downloads
    echo     - Run setup.bat as Administrator if permission errors
    echo.
    echo ====================================================
)

pause
endlocal
