"""
Utility functions and helpers for FIR Processing System
"""
import logging
import re
import shutil
from pathlib import Path
from typing import List

from config import TEMP_PDFS_DIR, CLEANUP_TEMP_FILES

logger = logging.getLogger(__name__)


def setup_logging():
    """Configure logging for the application"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def cleanup_temp_files():
    """
    Delete temporary files from temp, temp_pdfs, and downloads directories.
    Never delete output/PDFs/ or FIR_Master_Report.xlsx.
    """
    if not CLEANUP_TEMP_FILES:
        return

    import sys
    _REPO_DIR = Path(__file__).resolve().parent.parent
    if str(_REPO_DIR) not in sys.path:
        sys.path.insert(0, str(_REPO_DIR))

    from paths import TEMP_DIR, PROJECT_ROOT, PDF_DIR, EXCEL_OUTPUT_FILE

    temp_dirs_to_clean = [
        TEMP_DIR,
        PROJECT_ROOT / "temp_pdfs",
        PROJECT_ROOT / "downloads",
        _REPO_DIR / "temp_pdfs",
        _REPO_DIR / "downloads",
    ]

    for temp_dir in temp_dirs_to_clean:
        if not temp_dir.exists() or temp_dir == PDF_DIR or temp_dir.parent == PDF_DIR:
            continue
        try:
            for item in temp_dir.iterdir():
                # Safety guard: never touch permanent output files/folders
                if item == PDF_DIR or item == EXCEL_OUTPUT_FILE:
                    continue
                if item.is_file():
                    item.unlink()
                    logger.debug(f"Deleted temp file: {item}")
                elif item.is_dir():
                    shutil.rmtree(item, ignore_errors=True)
                    logger.debug(f"Deleted temp dir: {item}")
            logger.info(f"Cleaned temporary directory: {temp_dir}")
        except Exception as e:
            logger.error(f"Error cleaning temp directory {temp_dir}: {e}")



def validate_fir_links(raw_input: str) -> List[str]:
    """
    Validate and extract FIR links from user input

    Args:
        raw_input: Raw string containing URLs (newline or comma separated)

    Returns:
        List of valid FIR links
    """
    valid_links = []

    # Split by newlines and commas
    parts = re.split(r'[\n,]+', raw_input)

    # FIR link pattern
    link_pattern = re.compile(
        r'https?://citizen\.mppolice\.gov\.in/FIR/FIRView\.aspx\?num=\d+'
    )

    for part in parts:
        part = part.strip()
        if link_pattern.search(part):
            # Extract the full URL
            match = link_pattern.search(part)
            if match:
                url = match.group(0)
                if url not in valid_links:
                    valid_links.append(url)

    return valid_links


def print_summary(total_links: int, downloaded: int, validated: int, excel_file: Path):
    """Print processing summary"""
    print("\n" + "=" * 60)
    print("FIR PROCESSING SUMMARY")
    print("=" * 60)
    print(f"Total links provided: {total_links}")
    print(f"PDFs downloaded: {downloaded}")
    print(f"PDFs validated: {validated}")
    print(f"Excel report: {excel_file}")
    print("=" * 60)


def print_summary_html(processed: int, excel_file: Path):
    """Print HTML processing summary"""
    print("\n" + "=" * 60)
    print("FIR HTML PROCESSING SUMMARY")
    print("=" * 60)
    print(f"Successfully processed: {processed}")
    print(f"Excel report: {excel_file}")
    print("=" * 60)


def get_file_size(file_path: Path) -> str:
    """
    Get human-readable file size

    Args:
        file_path: Path to file

    Returns:
        Formatted file size string
    """
    if not file_path.exists():
        return "N/A"

    size_bytes = file_path.stat().st_size
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TB"


def get_fir_number_from_link(url: str) -> str:
    """
    Extract FIR number from portal URL

    Args:
        url: FIR portal URL

    Returns:
        FIR number string or empty string
    """
    match = re.search(r'num=(\d+)', url)
    return match.group(1) if match else ""