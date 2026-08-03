"""
Shared path configuration for MP Police FIR Automation pipeline.
Centralizes all canonical inputs, outputs, and pipeline validation settings.
"""
from pathlib import Path

# The canonical project root directory
PROJECT_ROOT = Path(__file__).resolve().parent

# Canonical input folder & files
INPUT_DIR = PROJECT_ROOT / "input"
LINKS_FILE = INPUT_DIR / "links.txt"
VALIDATED_LINKS_FILE = INPUT_DIR / "links_validated.txt"

# Toggle to fallback to input/links.txt if validation is disabled
VALIDATION_ENABLED = True

# Single permanent output folders
OUTPUT_DIR = PROJECT_ROOT / "output"
OUTPUT_FOLDER = OUTPUT_DIR

PDF_DIR = OUTPUT_DIR / "PDFs"
PDF_FOLDER = PDF_DIR
PDFS_DIR = PDF_DIR

LOG_DIR = OUTPUT_DIR / "logs"
LOG_FOLDER = LOG_DIR

EXCEL_OUTPUT_FILE = OUTPUT_DIR / "FIR_Master_Report.xlsx"

# Temporary, progress, and archive folders
TEMP_DIR = PROJECT_ROOT / "temp"
TEMP_FOLDER = TEMP_DIR
TEMP_PDFS_DIR = TEMP_DIR

PROGRESS_DIR = PROJECT_ROOT / "progress"
PROGRESS_FOLDER = PROGRESS_DIR

ARCHIVE_DIR = PROJECT_ROOT / "archive"

def ensure_directories():
    """Create all required pipeline directories automatically if they do not exist."""
    for directory in (INPUT_DIR, OUTPUT_DIR, PDF_DIR, LOG_DIR, TEMP_DIR, PROGRESS_DIR, ARCHIVE_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    if not LINKS_FILE.exists():
        LINKS_FILE.touch()

# Automatically create directories on module import
ensure_directories()

