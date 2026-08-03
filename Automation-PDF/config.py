"""
Configuration for FIR Processing System
All paths are project-relative — no hardcoded user directories.
"""
import sys
from pathlib import Path

# Directory that contains this config.py file (Automation-PDF/)
PROJECT_ROOT = Path(__file__).resolve().parent

# Ensure parent directory (repo root) is in sys.path to import paths.py
_REPO_DIR = PROJECT_ROOT.parent
if str(_REPO_DIR) not in sys.path:
    sys.path.insert(0, str(_REPO_DIR))

from paths import (
    PROJECT_ROOT as REPO_ROOT,
    INPUT_DIR,
    OUTPUT_DIR,
    PDF_DIR,
    PDF_FOLDER,
    LOG_DIR,
    TEMP_DIR as TEMP_PDFS_DIR,
    PROGRESS_DIR,
    ARCHIVE_DIR,
    LINKS_FILE,
    VALIDATED_LINKS_FILE,
    EXCEL_OUTPUT_FILE,
    ensure_directories,
)

# Ensure required directories exist
ensure_directories()

# ── Legacy aliases (kept for backward-compatibility with existing imports) ────
BASE_DIR = PROJECT_ROOT   # some modules import BASE_DIR directly
OUTPUT_FOLDER = OUTPUT_DIR
TEMP_FOLDER = TEMP_PDFS_DIR
LOG_FOLDER = LOG_DIR


# ── FIR Portal Settings ───────────────────────────────────────────────────────
FIR_PORTAL_URL = "https://citizen.mppolice.gov.in/FIRPrintView.aspx"
FIR_BASE_URL   = "https://citizen.mppolice.gov.in/FIRPrintView.aspx?num="

# ── Playwright Settings ───────────────────────────────────────────────────────
PLAYWRIGHT_TIMEOUT      = 60000   # 60 seconds
PLAYWRIGHT_WAIT_TIMEOUT = 30000   # 30 seconds
PAGE_LOAD_TIMEOUT       = 45000   # 45 seconds

# ── PDF Processing ────────────────────────────────────────────────────────────
MAX_PDF_WAIT_TIME   = 30000   # 30 seconds for PDF download
PDF_DOWNLOAD_DELAY  = 2000    # 2 seconds delay after download click

# ── BNS Section Validation for PDF ───────────────────────────────────────────
# Only process FIRs containing these target BNS sections
TARGET_BNS_SECTIONS = [
    "281",      # Rash Driving
    "125(a)",   # Injuries / Fracture
    "106(1)",   # Death
    "324",      # Property Damage
    "303(2)",   # Theft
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

# ── Excel Output ──────────────────────────────────────────────────────────────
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
    # New columns: accident time (Point 3)
    "Accident Time From",
    "Accident Time To",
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

# ── Logging ───────────────────────────────────────────────────────────────────
LOG_LEVEL = "INFO"
LOG_FILE  = LOG_DIR / "fir_processing.log"

# ── Processing ────────────────────────────────────────────────────────────────
BATCH_SIZE          = 5     # Number of concurrent Playwright instances
CLEANUP_TEMP_FILES  = True  # Delete temp PDFs after processing
