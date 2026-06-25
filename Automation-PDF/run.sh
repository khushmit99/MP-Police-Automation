#!/bin/bash
# Quick Start Script for FIR Processing System (Linux/macOS)

echo ""
echo "============================================================"
echo "FIR Link Processing and Excel Reporting System"
echo "============================================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.8+ from https://www.python.org/"
    exit 1
fi

echo "[+] Python found: $(python3 --version)"
echo ""

# Check if .venv exists
if [ ! -d ".venv" ]; then
    echo "[*] Creating virtual environment..."
    python3 -m venv .venv
    if [ $? -ne 0 ]; then
        echo "ERROR: Failed to create virtual environment"
        exit 1
    fi
    echo "[+] Virtual environment created"
else
    echo "[+] Virtual environment found"
fi

echo ""
echo "[*] Activating virtual environment..."
source .venv/bin/activate

echo "[+] Virtual environment activated"
echo ""

# Check if requirements are installed
echo "[*] Checking dependencies..."
pip list | grep -i "playwright\|pdfplumber\|pandas\|openpyxl" > /dev/null
if [ $? -ne 0 ]; then
    echo "[!] Dependencies not found. Installing..."
    pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "ERROR: Failed to install requirements"
        exit 1
    fi
    echo "[+] Dependencies installed"
    echo ""
    
    echo "[*] Installing Playwright browsers..."
    python -m playwright install
    if [ $? -ne 0 ]; then
        echo "ERROR: Failed to install Playwright browsers"
        exit 1
    fi
    echo "[+] Playwright browsers installed"
else
    echo "[+] All dependencies found"
fi

echo ""
echo "============================================================"
echo "[+] System Ready!"
echo "============================================================"
echo ""
echo "Starting FIR Processing System..."
echo ""

python main.py
