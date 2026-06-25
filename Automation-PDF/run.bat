@echo off
REM Quick Start Script for FIR Processing System (Windows)

echo.
echo ============================================================
echo FIR Link Processing and Excel Reporting System
echo ============================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)

echo [+] Python found
echo.

REM Check if .venv exists
if not exist ".venv" (
    echo [*] Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
    echo [+] Virtual environment created
) else (
    echo [+] Virtual environment found
)

echo.
echo [*] Activating virtual environment...
call .venv\Scripts\activate.bat

echo [+] Virtual environment activated
echo.

REM Check if requirements are installed
echo [*] Checking dependencies...
pip list | findstr /i "playwright pdfplumber pandas openpyxl" >nul
if errorlevel 1 (
    echo [!] Dependencies not found. Installing...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install requirements
        pause
        exit /b 1
    )
    echo [+] Dependencies installed
    echo.
    
    echo [*] Installing Playwright browsers...
    python -m playwright install
    if errorlevel 1 (
        echo ERROR: Failed to install Playwright browsers
        pause
        exit /b 1
    )
    echo [+] Playwright browsers installed
) else (
    echo [+] All dependencies found
)

echo.
echo ============================================================
echo [+] System Ready!
echo ============================================================
echo.
echo Starting FIR Processing System...
echo.

python main.py

echo.
pause
