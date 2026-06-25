"""
Configuration for FIR Processing System
"""
from pathlib import Path

# Base directories
BASE_DIR = Path(__file__).parent
TEMP_PDFS_DIR = BASE_DIR / "temp_pdfs"
OUTPUT_DIR = BASE_DIR / "output"

# Ensure directories exist
TEMP_PDFS_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# FIR Portal Settings
FIR_PORTAL_URL = "https://citizen.mppolice.gov.in/FIRPrintView.aspx"
FIR_BASE_URL = "https://citizen.mppolice.gov.in/FIRPrintView.aspx?num="

# Playwright Settings
PLAYWRIGHT_TIMEOUT = 60000  # 60 seconds
PLAYWRIGHT_WAIT_TIMEOUT = 30000  # 30 seconds
PAGE_LOAD_TIMEOUT = 45000  # 45 seconds

# PDF Processing
MAX_PDF_WAIT_TIME = 30000  # 30 seconds for PDF download
PDF_DOWNLOAD_DELAY = 2000  # 2 seconds delay after download click

# BNS Section Validation for PDF
# Only process FIRs containing these target BNS sections
TARGET_BNS_SECTIONS = [
    "281",      # Rash Driving
    "125(a)",   # Injuries / Fracture
    "106(1)",   # Death
    "324",      # Property Damage
]

# Validation mode: "bns" (BNS sections) or "keywords" (generic keywords)
VALIDATION_MODE = "bns"

# Legacy keywords (used if VALIDATION_MODE is "keywords")
REQUIRED_KEYWORDS = [
    "FIR",
    "Police Station",
    "thana",
    "Date",
    "Section",
]

# Excel Output
EXCEL_OUTPUT_FILE = OUTPUT_DIR / "FIR_Master_Report.xlsx"

# Excel Columns
EXCEL_COLUMNS = [
    "No.",
    "Court Name",
    "Police Station Name",
    "FIR No.",
    "Vehicle Number",
    "IPC Under Section",
    "FIR Date",
    "accident date",
    "Delay Day",
    "Hyper Link",
    "PDF Name (auto)",
    "thana",
    "dist",
    # --- New columns added in batch: complainant / IO fields ---
    "Complainant Name",
    "Complainant Mobile",
    "First Information Contents",
    "IO Name",
    "IO Rank",
    "IO Badge No",
]

# Logging
LOG_LEVEL = "INFO"
LOG_FILE = BASE_DIR / "fir_processing.log"

# Processing
BATCH_SIZE = 5  # Number of concurrent Playwright instances
CLEANUP_TEMP_FILES = True  # Delete temp PDFs after processing
