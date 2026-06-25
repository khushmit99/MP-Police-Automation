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
    """Delete temporary PDF files from temp_pdfs directory"""
    if not CLEANUP_TEMP_FILES:
        return

    temp_dir = Path(TEMP_PDFS_DIR)
    if not temp_dir.exists():
        return

    try:
        for file in temp_dir.iterdir():
            if file.is_file():
                file.unlink()
                logger.debug(f"Deleted temp file: {file}")
        logger.info(f"Cleaned temporary files from {TEMP_PDFS_DIR}")
    except Exception as e:
        logger.error(f"Error cleaning temp files: {e}")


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