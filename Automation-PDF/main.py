"""
FIR Link Processing System - Production Entry Point
Single runnable file: python main.py

Merges verified improvements:
- Stabilized FIRDataExtractor (hybrid + OCR locations)
- Per-link error handling with continue on failure
- Structured logging (LINK:, DOWNLOAD:, PDF:, OCR:, EXTRACTION:, EXCEL:)
- Success rate tracking for 8 fields
- failed_links.csv in logs/
- Uses modern extractor (not old BatchExtractor)
"""

import asyncio
import collections
import csv
import json
import logging
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from urllib.parse import urlparse

from openpyxl import load_workbook

from playwright_downloader import download_firs
from extractor import FIRDataExtractor
from excel_writer import create_fir_excel_report
from config import EXCEL_COLUMNS, EXCEL_OUTPUT_FILE, LOG_FILE, LOG_DIR, LINKS_FILE

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Production paths
# FAILED_LINKS_FILE lives inside the project log directory (portable)
FAILED_LINKS_FILE = LOG_DIR / "failed_links.csv"
# INPUT_LINKS_FILE: prefer explicit CLI argument, then the shared links.txt
BASE_DIR = Path(__file__).resolve().parent
INPUT_LINKS_FILE = (
    Path(sys.argv[1]).resolve()
    if len(sys.argv) > 1
    else BASE_DIR.parent / "links.txt"
)

# Success tracking (8 fields)
SUCCESS_TRACKER = {
    "fir_no": 0, "ipc": 0, "fir_date": 0, "accident_date": 0,
    "vehicle_number": 0, "court_name": 0, "police_station_name": 0, "district": 0
}
TOTAL_PROCESSED = 0
SUCCESSFUL_PROCESSED = 0
FAILED_PROCESSED = 0
DOWNLOADS_SUCCEEDED = 0
FAILURE_BREAKDOWN = collections.defaultdict(int)


def init_failed_links_file():
    FAILED_LINKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(FAILED_LINKS_FILE, 'w', newline='', encoding='utf-8') as f:
        csv.writer(f).writerow(['Link', 'Failure Reason', 'Exception Type', 'Timestamp', 'Processing Stage'])


def log_failed_link(link: str, reason: str, exc_type: str, stage: str):
    timestamp = datetime.now().isoformat(timespec='seconds')
    with open(FAILED_LINKS_FILE, 'a', newline='', encoding='utf-8') as f:
        csv.writer(f).writerow([link, reason, exc_type, timestamp, stage])


def log_step(step: str, message: str):
    """Structured logging as per production requirements"""
    print(f"{step}: {message}")
    logger.info(f"[{step}] {message}")


def update_success(data: dict):
    global SUCCESSFUL_PROCESSED
    SUCCESSFUL_PROCESSED += 1

    if data.get("fir_no"):
        SUCCESS_TRACKER["fir_no"] += 1
    if data.get("ipc_section"):
        SUCCESS_TRACKER["ipc"] += 1
    if data.get("fir_date"):
        SUCCESS_TRACKER["fir_date"] += 1
    if data.get("accident_date"):
        SUCCESS_TRACKER["accident_date"] += 1
    if data.get("vehicle_number"):
        SUCCESS_TRACKER["vehicle_number"] += 1
    if data.get("court_name"):
        SUCCESS_TRACKER["court_name"] += 1
        SUCCESS_TRACKER["district"] += 1   # court_name holds district
    if data.get("police_station_name"):
        SUCCESS_TRACKER["police_station_name"] += 1


async def process_single_link(link: str, index: int, total: int) -> Optional[Dict]:
    global DOWNLOADS_SUCCEEDED, TOTAL_PROCESSED
    TOTAL_PROCESSED += 1

    log_step("LINK", f"Processing link {index}/{total}: {link}")

    current_stage = "Initialization"
    try:
        current_stage = "Download"
        # DOWNLOAD
        log_step("DOWNLOAD", "Downloading PDF...")
        results = await download_firs([link])
        if not results or not results[0]:
            raise Exception("Download returned no results")
        pdf_path, pdf_filename, source_link = results[0]
        DOWNLOADS_SUCCEEDED += 1
        log_step("DOWNLOAD", f"Success - {pdf_filename}")

        current_stage = "Extraction"
        # EXTRACTION (uses stabilized hybrid + OCR location fallback)
        log_step("PDF", f"Extracting from {pdf_filename}...")
        log_step("OCR", "OCR location fallback will be used automatically if text fails for Court/PS/District")
        log_step("EXTRACTION", "Running stabilized hybrid extraction...")

        extractor = FIRDataExtractor()
        data = extractor.extract_from_pdf(str(pdf_path))

        log_step("EXTRACTION", f"FIR No: {data.get('fir_no')}, IPC: {data.get('ipc_section')}")

        current_stage = "Parsing"
        # Track success (even if some fields are missing)
        update_success(data)

        log_step("EXCEL", "Data ready for report")
        return {"data": data, "source_link": source_link or link, "pdf_path": pdf_path}

    except Exception as e:
        global FAILED_PROCESSED
        FAILED_PROCESSED += 1
        exc_type = type(e).__name__
        error_msg = str(e)[:300]
        
        # Determine human-readable reason
        reason = "Unexpected exception"
        err_lower = error_msg.lower()
        if current_stage == "Download":
            if "timeout" in err_lower:
                reason = "Network timeout"
            elif "4" in err_lower or "5" in err_lower or "http" in err_lower:
                reason = "HTTP error"
            else:
                reason = "PDF download failed"
        elif current_stage == "Extraction":
            if "open" in err_lower or "read" in err_lower or "pdf" in err_lower or "file" in err_lower:
                reason = "PDF could not be opened"
            elif "ocr" in err_lower or "tesseract" in err_lower:
                reason = "OCR extraction failed"
            else:
                reason = "Parsing error"
        elif current_stage == "Parsing":
            reason = "Parsing error"

        FAILURE_BREAKDOWN[reason] += 1

        log_step("ERROR", f"Link {index} failed during {current_stage}: {reason} - {error_msg}")
        log_failed_link(link, reason, exc_type, current_stage)
        return None


async def process_batch(links: List[str]):
    global TOTAL_PROCESSED, SUCCESSFUL_PROCESSED, FAILED_PROCESSED, DOWNLOADS_SUCCEEDED
    FIRDataExtractor.reset_counters()
    TOTAL_PROCESSED = 0
    SUCCESSFUL_PROCESSED = 0
    FAILED_PROCESSED = 0
    DOWNLOADS_SUCCEEDED = 0
    FAILURE_BREAKDOWN.clear()
    for key in SUCCESS_TRACKER:
        SUCCESS_TRACKER[key] = 0

    init_failed_links_file()
    results = []

    for idx, link in enumerate(links, 1):
        result = await process_single_link(link, idx, len(links))
        if result:
            results.append(result)
        # Always continue - never stop the batch

    return results


def write_excel(results: List[Dict]) -> bool:
    if not results:
        log_step("EXCEL", "No successful extractions to write")
        return False

    fir_records = [r["data"] for r in results]
    source_links = [r["source_link"] for r in results]

    return create_fir_excel_report(fir_records, source_links, Path(EXCEL_OUTPUT_FILE))


def validate_excel_output(results: List[Dict], excel_created: bool) -> bool:
    expected_rows = len(results)
    output_file = Path(EXCEL_OUTPUT_FILE)

    if expected_rows == 0:
        log_step("VALIDATION", "No successful rows expected; Excel validation skipped")
        return not excel_created

    if not excel_created:
        log_step("VALIDATION", "Excel writer reported failure")
        return False
    if not output_file.exists() or output_file.stat().st_size == 0:
        log_step("VALIDATION", f"Excel file missing or empty: {output_file}")
        return False

    try:
        workbook = load_workbook(output_file, read_only=True, data_only=True)
        worksheet = workbook.active
        headers = [cell.value for cell in worksheet[1]]
        missing_columns = [col for col in EXCEL_COLUMNS if col not in headers]
        row_count = max(worksheet.max_row - 1, 0)
        workbook.close()
    except Exception as exc:
        log_step("VALIDATION", f"Excel validation failed: {str(exc)[:300]}")
        return False

    if missing_columns:
        log_step("VALIDATION", f"Missing required columns: {missing_columns}")
        return False
    if row_count != expected_rows:
        log_step("VALIDATION", f"Row count mismatch: expected {expected_rows}, found {row_count}")
        return False

    log_step("VALIDATION", f"Excel validation passed: {row_count} rows, all required columns present")
    return True


def print_final_rates():
    print("\n" + "=" * 70)
    print("PRODUCTION RUN - FINAL FIELD SUCCESS RATES")
    print("=" * 70)
    print(f"Total successful links: {SUCCESSFUL_PROCESSED}")

    display = {
        "fir_no": "FIR No",
        "ipc": "IPC",
        "fir_date": "FIR Date",
        "accident_date": "Accident Date",
        "vehicle_number": "Vehicle Number",
        "court_name": "Court Name",
        "police_station_name": "Police Station",
        "district": "District"
    }

    for key, count in SUCCESS_TRACKER.items():

       if SUCCESSFUL_PROCESSED > 0:
           
           # pyrefly: ignore [division-by-zero]
           rate = (count / SUCCESSFUL_PROCESSED) * 100
       else:
           rate = 0

    print(f"  {display.get(key, key)}: {count}/{SUCCESSFUL_PROCESSED} ({rate:.1f}%)")

    print("=" * 70)


def load_links() -> List[str]:
    """
    Load FIR links from shared links.txt file.
    Exits if missing or empty.
    """
    exists = INPUT_LINKS_FILE.exists()
    size_bytes = 0
    if exists:
        try:
            size_bytes = INPUT_LINKS_FILE.stat().st_size
        except Exception:
            pass

    print("----------------------------------------")
    print("INPUT LINK FILE")
    print("----------------------------------------")
    print()
    print("Resolved Path:")
    print(INPUT_LINKS_FILE)
    print()
    print("Exists:")
    print(exists)
    print()
    print("Size:")
    print(f"{size_bytes} bytes")
    print()
    print("----------------------------------------")

    if not exists:
        print("links.txt not found.")
        sys.exit(1)

    try:
        content = INPUT_LINKS_FILE.read_text(encoding="utf-8")
        links = [line.strip() for line in content.splitlines() if line.strip()]
    except Exception as e:
        logger.error(f"Error reading file: {e}")
        sys.exit(1)

    valid_links = validate_and_deduplicate_links(links)

    if not valid_links:
        print("File exists but contains no valid links.")
        sys.exit(1)

    print(f"Loaded {len(valid_links)} links.")
    logger.info(f"Loaded {len(valid_links)} links from {INPUT_LINKS_FILE.name}.")
    logger.info("Starting PDF extraction...")
    return valid_links


def validate_url(url: str) -> bool:
    """Validate that a string is a properly formatted URL"""
    try:
        result = urlparse(url.strip())
        # Check for proper scheme and netloc
        return all([result.scheme in ['http', 'https'], result.netloc])
    except Exception:
        return False


def validate_and_deduplicate_links(links: List[str]) -> List[str]:
    """Validate URLs and remove duplicates"""
    valid_links = []
    seen = set()
    
    for link in links:
        link = link.strip()
        if link and validate_url(link) and link not in seen:
            valid_links.append(link)
            seen.add(link)
    
    return valid_links


def get_interactive_input() -> List[str]:
    """
    Prompt user to paste FIR links in the terminal.
    Accept one link per line OR comma-separated links.
    User presses Enter twice when done.
    """
    print("\n" + "=" * 70)
    print("FIR LINK PROCESSING SYSTEM")
    print("Paste FIR links (one per line, or comma-separated):")
    print()
    print("Example:")
    print("https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=...")
    print()
    print("Press Enter twice when done:")
    print("=" * 70 + "\n")
    
    lines = []
    empty_count = 0
    
    while True:
        try:
            line = input().strip()
            
            if not line:
                empty_count += 1
                if empty_count >= 2:  # Two consecutive empty lines = done
                    break
            else:
                empty_count = 0
                lines.append(line)
        except EOFError:
            # Handle EOF (e.g., when running in non-interactive environment)
            break
    
    # Process all collected lines
    all_links = []
    
    for line in lines:
        # Handle both comma-separated and newline-separated links
        if ',' in line:
            all_links.extend([link.strip() for link in line.split(',') if link.strip()])
        else:
            all_links.append(line)
    
    # Validate and deduplicate
    valid_links = validate_and_deduplicate_links(all_links)
    
    if not valid_links:
        print("No valid FIR links found.")
        sys.exit(0)
    
    return valid_links


async def main():
    print("=" * 70)
    print("FIR PROCESSING SYSTEM - PRODUCTION")
    print("=" * 70)

    links = load_links()
    
    # Startup logging as per production requirements
    print("\n" + "=" * 70)
    print("STARTUP INFORMATION")
    print("=" * 70)
    
    # Determine input source
    if INPUT_LINKS_FILE.exists() and INPUT_LINKS_FILE.read_text(encoding="utf-8").strip():
        source = str(INPUT_LINKS_FILE)
    else:
        source = "Interactive terminal input"
    
    print(f"Source: {source}")
    print(f"LINKS LOADED: {len(links)}")
    print(f"FIRST LINK: {links[0] if links else 'N/A'}")
    print("=" * 70 + "\n")

    results = await process_batch(links)

    # --- IPC FILTERING ---
    import re
    target_ipcs = ["281", "125(a)", "106(1)", "324"]
    filtered_results = []
    total_kept = 0
    total_skipped = 0

    print("\n" + "=" * 70)
    print("IPC FILTERING")
    print("=" * 70)
    
    for r in results:
        data = r["data"]
        ipc_str = data.get("ipc_section", "")
        fir_no = data.get("fir_no", "Unknown")
        
        kept = False
        if ipc_str and ipc_str.strip() not in ("NA", "None"):
            for target in target_ipcs:
                pat = re.escape(target).replace(r'\(', r'\s*\(').replace(r'\)', r'\)\s*')
                # \b ensures we match word boundary at start, (?!\d|[a-zA-Z]) ensures it doesn't match 281A
                if re.search(r'\b' + pat + r'(?!\d|[a-zA-Z])', ipc_str, re.IGNORECASE):
                    kept = True
                    break
        
        if kept:
            print(f"KEEP: FIR {fir_no} | IPC = {ipc_str}")
            filtered_results.append(r)
            total_kept += 1
        else:
            display_ipc = ipc_str if ipc_str else "<blank>"
            print(f"SKIP: FIR {fir_no} | IPC = {display_ipc}")
            total_skipped += 1

    print("-" * 70)
    print(f"Total processed: {len(results)}")
    print(f"Total kept: {total_kept}")
    print(f"Total skipped because of IPC filtering: {total_skipped}")
    print("=" * 70 + "\n")
    # ---------------------

    excel_created = write_excel(filtered_results)
    validation_ok = validate_excel_output(filtered_results, excel_created)

    print_final_rates()
    FIRDataExtractor.print_coverage_report()
    if not validation_ok:
        raise SystemExit(1)
        
    summary_csv_path = LOG_DIR / "failure_summary.csv"
    if FAILURE_BREAKDOWN:
        sorted_failures = sorted(FAILURE_BREAKDOWN.items(), key=lambda x: x[1], reverse=True)
        with open(summary_csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Failure Reason', 'Count'])
            for reason, count in sorted_failures:
                writer.writerow([reason, count])

    print(f"\n{'=' * 40}")
    print("FAILURE BREAKDOWN")
    print(f"{'=' * 40}")
    if FAILURE_BREAKDOWN:
        for reason, count in sorted_failures[:5]:
            print(f"{reason:<24}: {count}")
        print(f"{'=' * 40}")
    else:
        print("No failures detected.")

    print(f"\n{'=' * 40}")
    print("PDF EXTRACTION COMPLETE")
    print(f"{'=' * 40}")
    print(f"Total Processed URLs : {TOTAL_PROCESSED}")
    print(f"Successful URLs      : {SUCCESSFUL_PROCESSED}")
    print(f"Failed URLs          : {FAILED_PROCESSED}")

    if FAILED_PROCESSED > TOTAL_PROCESSED or SUCCESSFUL_PROCESSED + FAILED_PROCESSED != TOTAL_PROCESSED:
        print("\n[WARNING] Diagnostic Check Failed: Inconsistent URL Accounting!")
        print(f"  Total Expected  : {TOTAL_PROCESSED}")
        print(f"  Successful Count: {SUCCESSFUL_PROCESSED}")
        print(f"  Failed Count    : {FAILED_PROCESSED}")
        print(f"  Sum (Succ+Fail) : {SUCCESSFUL_PROCESSED + FAILED_PROCESSED}")

    print(f"Excel Output         : {EXCEL_OUTPUT_FILE}")
    print(f"Failed Links Output  : {FAILED_LINKS_FILE}")
    if FAILURE_BREAKDOWN:
        print(f"Failure Summary      : {summary_csv_path}")
    print(f"Status               : SUCCESS")
    print(f"{'=' * 40}\n")

    pdf_stats = {
        "total_processed_urls": TOTAL_PROCESSED,
        "successful_urls": SUCCESSFUL_PROCESSED,
        "failed_urls": FAILED_PROCESSED,
        "success_rate_percent": round(SUCCESSFUL_PROCESSED / TOTAL_PROCESSED * 100, 2) if TOTAL_PROCESSED else 0.0,
        "failure_rate_percent": round(FAILED_PROCESSED / TOTAL_PROCESSED * 100, 2) if TOTAL_PROCESSED else 0.0,
        "excel_output_path": str(Path(EXCEL_OUTPUT_FILE).resolve()),
        "failed_links_output_path": str(Path(FAILED_LINKS_FILE).resolve()),
        "failure_summary_output_path": str(summary_csv_path.resolve()) if FAILURE_BREAKDOWN else None
    }
    with open(LOG_DIR / "pdf_run_stats.json", "w") as f:
        json.dump(pdf_stats, f)


if __name__ == "__main__":
    asyncio.run(main())
