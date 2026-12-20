@echo off
:: ============================================================
:: MP Police FIR Automation -- One-click Setup (Windows)
:: ============================================================
:: * Finds a compatible 64-bit Python (3.12 preferred, 3.13-3.14 ok)
::   by EXECUTING it and checking the exit code -- never by parsing
::   text, so the Microsoft Store "python" stub cannot break setup.
:: * Installs Python 3.12 with winget if nothing compatible exists.
:: * Creates / reuses ONE virtual environment: Automation-PDF\.venv
::   (the same one extracter-link\scraper.py --run-pdf uses).
:: * Safe to re-run: never touches input\, output\, progress\ or
::   the Chrome login profile.
:: * Every path is quoted, so spaces in user names / folders work.
:: ============================================================

:: Capture the repo folder BEFORE enabling delayed expansion so that
:: special characters in the path are preserved.
setlocal DisableDelayedExpansion
set "REPO_DIR=%~dp0"
if "%REPO_DIR:~-1%"=="\" set "REPO_DIR=%REPO_DIR:~0,-1%"
setlocal EnableDelayedExpansion

title MP Police FIR Automation -- Setup
cd /d "!REPO_DIR!"
if errorlevel 1 (
    echo   ERROR: Cannot open the project folder: "!REPO_DIR!"
    goto :fail_exit
)

set "VENV_DIR=!REPO_DIR!\Automation-PDF\.venv"
set "VENV_PY=!VENV_DIR!\Scripts\python.exe"
set "PDF_REQ=!REPO_DIR!\Automation-PDF\requirements.txt"
set "LINK_REQ=!REPO_DIR!\extracter-link\requirements.txt"
set "PROBE_DIR=!TEMP!"
if not defined PROBE_DIR set "PROBE_DIR=!REPO_DIR!"
set "PROBE_FILE=!PROBE_DIR!\mpfir_pyprobe_!RANDOM!.txt"
set "PY_EXE="
set "SETUP_OK=1"

:: Python snippet: exit 0 and print sys.executable only for 64-bit 3.12-3.14
set "PY_CHECK=import sys; v=sys.version_info[:2]; ok=(3,12)<=v<=(3,14) and sys.maxsize>2**32; print(sys.executable if ok else ''); sys.exit(0 if ok else 1)"

echo.
echo ====================================================
echo   MP Police FIR Automation -- Setup
echo ====================================================
echo   Project folder : "!REPO_DIR!"
echo   Virtual env    : "!VENV_DIR!"
echo ====================================================
echo.

:: ============================================================
:: [1/7] Python
:: ============================================================
echo [1/7] Looking for Python 3.12 - 3.13 and 3.14 are also accepted...
call :find_python
if defined PY_EXE goto :python_ok

echo   No compatible 64-bit Python 3.12 - 3.14 was found.
call :install_python_winget
call :find_python
if defined PY_EXE goto :python_ok

call :python_install_help
goto :fail_exit

:python_ok
echo   Using Python : "!PY_EXE!"
"!PY_EXE!" --version
echo.

:: ============================================================
:: [2/7] Virtual environment
:: ============================================================
echo [2/7] Preparing virtual environment...
if exist "!REPO_DIR!\.venv\Scripts\python.exe" echo   NOTE: An old unused "!REPO_DIR!\.venv" exists. It is safe to delete.

if not exist "!VENV_DIR!\" goto :venv_create
if not exist "!VENV_PY!" goto :venv_rebuild

"!VENV_PY!" -c "!PY_CHECK!" >nul 2>&1
if !errorlevel! equ 0 goto :venv_reuse

echo   Existing .venv uses an incompatible or broken Python:
"!VENV_PY!" --version 2>nul

:venv_rebuild
echo   Rebuilding .venv - your input, output and progress files are NOT touched...
rmdir /s /q "!VENV_DIR!" >nul 2>&1
if exist "!VENV_DIR!\" (
    echo.
    echo   ERROR: Could not remove the old virtual environment:
    echo     "!VENV_DIR!"
    echo   Close VS Code, terminals and any running scraper, then run setup.bat again.
    goto :fail_exit
)

:venv_create
echo   Creating .venv ...
"!PY_EXE!" -m venv "!VENV_DIR!"
if !errorlevel! neq 0 (
    echo.
    echo   ERROR: Failed to create the virtual environment at:
    echo     "!VENV_DIR!"
    goto :fail_exit
)
echo   .venv created.
goto :venv_ready

:venv_reuse
echo   Existing .venv is compatible - reusing it.

:venv_ready
"!VENV_PY!" -m pip --version >nul 2>&1
if !errorlevel! neq 0 (
    echo   pip missing inside .venv - restoring with ensurepip...
    "!VENV_PY!" -m ensurepip --upgrade
)
"!VENV_PY!" -m pip --version >nul 2>&1
if !errorlevel! neq 0 (
    echo   ERROR: pip is not working inside .venv. Delete "!VENV_DIR!" and run setup.bat again.
    goto :fail_exit
)
echo.

:: ============================================================
:: [3/7] pip / setuptools / wheel
:: ============================================================
echo [3/7] Upgrading pip, setuptools and wheel...
"!VENV_PY!" -m pip install --upgrade pip setuptools wheel --disable-pip-version-check
if !errorlevel! neq 0 echo   WARNING: pip upgrade failed - continuing with the existing version.
echo.

:: ============================================================
:: [4/7] Project requirements
:: ============================================================
echo [4/7] Installing project requirements...
set "REQ_ARGS="
if exist "!PDF_REQ!" set REQ_ARGS=!REQ_ARGS! -r "!PDF_REQ!"
if exist "!LINK_REQ!" set REQ_ARGS=!REQ_ARGS! -r "!LINK_REQ!"
if not defined REQ_ARGS (
    echo   ERROR: No requirements.txt found in Automation-PDF or extracter-link.
    goto :fail_exit
)

"!VENV_PY!" -m pip install --disable-pip-version-check !REQ_ARGS!
if !errorlevel! equ 0 goto :reqs_ok
echo.
echo   First install attempt failed - retrying once...
"!VENV_PY!" -m pip install --disable-pip-version-check !REQ_ARGS!
if !errorlevel! equ 0 goto :reqs_ok
echo.
echo   ERROR: Could not install the Python packages.
echo   Check the internet connection - or proxy / firewall - and run setup.bat again.
goto :fail_exit

:reqs_ok
echo   Requirements installed.
echo.

:: ============================================================
:: [5/7] Verify the environment
:: ============================================================
echo [5/7] Verifying installed modules...
call :check_mod "playwright.sync_api" "Playwright"
call :check_mod "greenlet"            "greenlet"
call :check_mod "fitz"                "PyMuPDF"
call :check_mod "pdfplumber"          "pdfplumber"
call :check_mod "pandas"              "pandas"
call :check_mod "openpyxl"            "openpyxl"
call :check_mod "PIL"                 "Pillow"
call :check_mod "pytesseract"         "pytesseract"
call :check_mod "pdf2image"           "pdf2image"
call :check_mod "bs4"                 "beautifulsoup4"
call :check_mod "requests"            "requests"
call :check_mod "dateutil"            "python-dateutil"
echo.

:: ============================================================
:: [6/7] Playwright Chromium
:: ============================================================
echo [6/7] Installing Playwright Chromium - skipped automatically if already present...
"!VENV_PY!" -m playwright install chromium
if !errorlevel! neq 0 (
    echo   [FAIL] Playwright Chromium install failed. Retry later with:
    echo     "!VENV_PY!" -m playwright install chromium
    set "SETUP_OK=0"
) else (
    echo   [PASS] Playwright Chromium
)
echo.

:: ============================================================
:: [7/7] Runtime folders and external tools
:: ============================================================
echo [7/7] Preparing runtime folders...
:: paths.py creates input\, output\, output\PDFs, output\logs, temp\,
:: progress\, archive\ and an empty input\links.txt ONLY if missing.
"!VENV_PY!" -c "import paths; print('  [PASS] Runtime folders ready')"
if !errorlevel! neq 0 (
    echo   [FAIL] paths.py could not create the runtime folders.
    set "SETUP_OK=0"
)
if not exist "!REPO_DIR!\extracter-link\.chrome-profile\" mkdir "!REPO_DIR!\extracter-link\.chrome-profile" >nul 2>&1

set "CHROME_FOUND=0"
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "CHROME_FOUND=1"
if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "CHROME_FOUND=1"
if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" set "CHROME_FOUND=1"
if "!CHROME_FOUND!"=="1" (
    echo   [PASS] Google Chrome found
) else (
    echo   [WARN] Google Chrome not found - the link scraper needs it: https://www.google.com/chrome/
)

set "TESS_FOUND=0"
where tesseract >nul 2>&1
if !errorlevel! equ 0 set "TESS_FOUND=1"
if exist "%ProgramFiles%\Tesseract-OCR\tesseract.exe" set "TESS_FOUND=1"
if exist "%ProgramFiles(x86)%\Tesseract-OCR\tesseract.exe" set "TESS_FOUND=1"
if "!TESS_FOUND!"=="1" (
    echo   [PASS] Tesseract OCR found
) else (
    echo   [WARN] Tesseract OCR not found - OCR fallback disabled: https://github.com/UB-Mannheim/tesseract/wiki
)
echo.

:: ============================================================
:: Result
:: ============================================================
if exist "!PROBE_FILE!" del /f /q "!PROBE_FILE!" >nul 2>&1
echo ====================================================
if "!SETUP_OK!"=="1" (
    echo   SETUP COMPLETE
    echo ====================================================
    echo.
    echo   Full pipeline - scrape links, then download and extract PDFs:
    echo     "!VENV_PY!" "!REPO_DIR!\extracter-link\scraper.py" --run-pdf
    echo.
    echo   Run the stages separately:
    echo     "!VENV_PY!" "!REPO_DIR!\extracter-link\scraper.py"
    echo     "!VENV_PY!" "!REPO_DIR!\Automation-PDF\main.py"
    echo.
    echo ====================================================
    pause
    endlocal & endlocal & exit /b 0
)
echo   SETUP FINISHED WITH ERRORS
echo ====================================================
echo.
echo   Review the [FAIL] lines above. Common fixes:
echo     - Check the internet connection and run setup.bat again
echo     - Close VS Code / terminals using the .venv, then re-run
echo     - Delete "!VENV_DIR!" and run setup.bat again
echo.
pause
endlocal & endlocal & exit /b 1


:: ============================================================
:: Subroutines
:: ============================================================

:fail_exit
if exist "!PROBE_FILE!" del /f /q "!PROBE_FILE!" >nul 2>&1
echo.
echo ====================================================
echo   SETUP FAILED - see the message above.
echo ====================================================
echo.
pause
endlocal & endlocal & exit /b 1

:find_python
:: Fills PY_EXE with the full path of a compatible python.exe, or leaves it empty.
set "PY_EXE="
:: 1. Windows "py" launcher, in order of preference
for %%V in (3.12 3.13 3.14) do (
    if not defined PY_EXE call :probe_launcher "py" %%V
    if not defined PY_EXE call :probe_launcher "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" %%V
    if not defined PY_EXE call :probe_launcher "%SystemRoot%\py.exe" %%V
)
:: 2. Standard install folders: python.org / winget, and the Python install manager
for %%D in (Python312 Python313 Python314) do (
    if not defined PY_EXE call :probe_exe "%LOCALAPPDATA%\Programs\Python\%%D\python.exe"
    if not defined PY_EXE call :probe_exe "%ProgramFiles%\%%D\python.exe"
    if not defined PY_EXE call :probe_exe "%SystemDrive%\%%D\python.exe"
)
for %%V in (3.12 3.13 3.14) do (
    if not defined PY_EXE call :probe_exe "%LOCALAPPDATA%\Python\pythoncore-%%V-64\python.exe"
)
:: 3. Anything named python / python3 on PATH. The Microsoft Store stub
::    simply fails the exit-code check and is skipped.
if not defined PY_EXE for /f "delims=" %%P in ('where python 2^>nul') do (
    if not defined PY_EXE call :probe_exe "%%P"
)
if not defined PY_EXE for /f "delims=" %%P in ('where python3 2^>nul') do (
    if not defined PY_EXE call :probe_exe "%%P"
)
goto :eof

:probe_launcher
:: %1 = launcher name or full path, %2 = version such as 3.12
if defined PY_EXE goto :eof
if /i not "%~1"=="py" if not exist "%~1" goto :eof
"%~1" -%~2 -c "!PY_CHECK!" > "!PROBE_FILE!" 2>nul
if !errorlevel! neq 0 goto :eof
call :accept_probe
goto :eof

:probe_exe
:: %1 = full path to python.exe
if defined PY_EXE goto :eof
if not exist "%~1" goto :eof
"%~1" -c "!PY_CHECK!" > "!PROBE_FILE!" 2>nul
if !errorlevel! neq 0 goto :eof
call :accept_probe
goto :eof

:accept_probe
set "CAND="
if exist "!PROBE_FILE!" set /p CAND=<"!PROBE_FILE!"
if not defined CAND goto :eof
if not exist "!CAND!" goto :eof
set "PY_EXE=!CAND!"
goto :eof

:install_python_winget
where winget >nul 2>&1
if !errorlevel! neq 0 (
    echo   winget is not available on this PC - cannot install Python automatically.
    goto :eof
)
echo   Installing Python 3.12 - 64-bit, current user only - with winget.
echo   This can take a few minutes, please wait...
winget install --id Python.Python.3.12 --exact --scope user --silent --accept-package-agreements --accept-source-agreements
set "WINGET_RC=!errorlevel!"
if not "!WINGET_RC!"=="0" echo   winget finished with code !WINGET_RC! - checking whether Python is usable anyway...
goto :eof

:python_install_help
echo.
echo ====================================================
echo   Python 3.12 is required but could not be installed automatically.
echo ====================================================
echo   1. Open https://www.python.org/downloads/release/python-3129/
echo   2. Download "Windows installer - 64-bit"
echo   3. Run it and TICK "Add python.exe to PATH" on the first screen
echo   4. Click "Install Now", then run setup.bat again
goto :eof

:check_mod
:: %1 = import name, %2 = display name
"!VENV_PY!" -c "import %~1" >nul 2>&1
if !errorlevel! neq 0 goto :check_mod_fail
echo   [PASS] %~2
goto :eof
:check_mod_fail
echo   [FAIL] %~2 could not be imported
set "SETUP_OK=0"
goto :eof
