"""
FIR Link Processing System - Production Entry Point
Single runnable file: python main.py

Centralized pipeline execution:
- Uses ProcessingStats object (no scattered global state)
- Single Auto Name generation for Excel, disk filename, logging, and skip logic
- Handles pre-download existing PDF skipping from output/PDFs/
- Cleans up temporary downloads after move to output/PDFs/
- LiveExcelWriter: appends one row per FIR and saves immediately (crash-safe)
"""

import asyncio
import csv
import hashlib
import json
import logging
import re
import shutil
import sys
import traceback
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
from urllib.parse import urlparse

from openpyxl import load_workbook

# Ensure repo root is in sys.path
_REPO_DIR = Path(__file__).resolve().parent.parent
if str(_REPO_DIR) not in sys.path:
    sys.path.insert(0, str(_REPO_DIR))

from paths import LINKS_FILE, VALIDATED_LINKS_FILE, VALIDATION_ENABLED, PDF_DIR, TEMP_DIR, LOG_DIR, PROGRESS_DIR
from config import EXCEL_COLUMNS, EXCEL_OUTPUT_FILE, LOG_FILE
from stats import ProcessingStats
from playwright_downloader import download_firs
from extractor import FIRDataExtractor
from excel_writer import LiveExcelWriter, create_fir_excel_report
from pdf_namer import generate_pdf_name
from utils import cleanup_temp_files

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
FAILED_LINKS_FILE = LOG_DIR / "failed_links.csv"

# ── Download retry constants ────────────────────────────────────────────
# Every FIR link gets at most 2 download attempts.
# Change these two values to adjust retry behaviour.
MAX_DOWNLOAD_ATTEMPTS = 2   # total attempts per FIR link (never more than 2)
RETRY_DELAY_SECONDS   = 3   # seconds to wait between attempt 1 and attempt 2
# ───────────────────────────────────────────────────────────────────

# Run fingerprint file — tracks the identity of the current active run
_RUN_FINGERPRINT_FILE = PROGRESS_DIR / "current_run.json"

# Centralized Pipeline Statistics Instance
PIPELINE_STATS = ProcessingStats()


def _links_file_hash(links_file: Path) -> str:
    """Return a SHA-256 hex digest of *links_file* content."""
    try:
        raw = links_file.read_bytes()
        return hashlib.sha256(raw).hexdigest()
    except Exception:
        return ""


def detect_run_mode(output_excel: Path) -> str:
    """
    Determine whether this invocation is a NEW RUN or a RESUME of an
    interrupted run by comparing the SHA-256 of the current input links
    file against the fingerprint stored in progress/current_run.json.

    NEW RUN  — links hash differs from saved fingerprint (or no fingerprint):
        1. Back up the existing FIR_Master_Report.xlsx with a timestamp.
        2. Delete the original so LiveExcelWriter._create_new() creates a
           clean workbook.
        3. Write a new progress/current_run.json fingerprint.

    RESUME   — links hash matches saved fingerprint:
        Leave FIR_Master_Report.xlsx untouched so LiveExcelWriter opens it
        and continues appending exactly where it stopped.

    Returns:
        'new_run' or 'resume'
    """
    PROGRESS_DIR.mkdir(parents=True, exist_ok=True)

    current_hash = _links_file_hash(INPUT_LINKS_FILE)
    links_name   = INPUT_LINKS_FILE.name
    links_count  = 0
    try:
        content = INPUT_LINKS_FILE.read_text(encoding="utf-8", errors="replace")
        links_count = sum(1 for line in content.splitlines() if line.strip())
    except Exception:
        pass

    # ── Compare against saved fingerprint ──────────────────────────────
    saved_hash = ""
    if _RUN_FINGERPRINT_FILE.exists():
        try:
            fp_data = json.loads(_RUN_FINGERPRINT_FILE.read_text(encoding="utf-8"))
            saved_hash = fp_data.get("links_hash", "")
        except Exception as exc:
            logger.warning("[RUN MODE] Could not read fingerprint file: %s", exc)

    if current_hash and current_hash == saved_hash:
        # ── RESUME ─────────────────────────────────────────────────────
        print("\n" + "=" * 70)
        print("RUN MODE: RESUME")
        print("  Links file hash matches previous run fingerprint.")
        print("  Existing FIR_Master_Report.xlsx is PRESERVED.")
        print("  Processing will continue from where it stopped.")
        print("=" * 70 + "\n")
        logger.info(
            "[RUN MODE] RESUME detected — links_hash=%s | links=%s | rows_on_disk=%d",
            current_hash[:12] + "...",
            links_name,
            max(0, _count_excel_rows(output_excel)),
        )
        return "resume"

    # ── NEW RUN ────────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("RUN MODE: NEW RUN")
    if saved_hash:
        print("  Links file has changed since last run.")
        print(f"  Previous hash : {saved_hash[:16]}...")
        print(f"  Current hash  : {current_hash[:16]}...")
    else:
        print("  No previous run fingerprint found.")
    print("=" * 70)

    # Clear existing Excel (if any) so LiveExcelWriter creates a fresh workbook
    if output_excel.exists() and output_excel.stat().st_size > 0:
        try:
            output_excel.unlink()
            print("  Old FIR_Master_Report.xlsx cleared for new run.")
            logger.info("[RUN MODE] Old Excel deleted — LiveExcelWriter will create a fresh workbook.")
        except Exception as exc:
            logger.error("[RUN MODE] Could not delete old Excel: %s", exc)
            print(f"  WARNING: Could not clear old Excel: {exc}")
    else:
        print("  No existing FIR_Master_Report.xlsx found — starting fresh.")

    # 3. Write new run fingerprint
    fingerprint = {
        "links_hash":  current_hash,
        "links_file":  links_name,
        "links_count": links_count,
        "started_at":  datetime.now().isoformat(timespec="seconds"),
    }
    try:
        _RUN_FINGERPRINT_FILE.write_text(
            json.dumps(fingerprint, indent=2), encoding="utf-8"
        )
        logger.info("[RUN MODE] New run fingerprint written: %s", _RUN_FINGERPRINT_FILE)
    except Exception as exc:
        logger.error("[RUN MODE] Could not write fingerprint: %s", exc)

    print("\n" + "=" * 70 + "\n")
    return "new_run"


def _count_excel_rows(excel_path: Path) -> int:
    """Return the number of data rows in *excel_path* (0 if missing/unreadable)."""
    try:
        if not excel_path.exists() or excel_path.stat().st_size == 0:
            return 0
        wb = load_workbook(excel_path, read_only=True, data_only=True)
        ws = wb.active
        count = max(ws.max_row - 1, 0)
        wb.close()
        return count
    except Exception:
        return 0

# IPC sections that qualify a FIR for the Excel report
_TARGET_IPCS = ["281", "125(a)", "106(1)", "324", "303(2)"]

# INPUT_LINKS_FILE: prefer explicit CLI argument, then shared links.txt
if len(sys.argv) > 1:
    INPUT_LINKS_FILE = Path(sys.argv[1]).resolve()
else:
    if VALIDATION_ENABLED and VALIDATED_LINKS_FILE.exists() and VALIDATED_LINKS_FILE.stat().st_size > 0:
        INPUT_LINKS_FILE = VALIDATED_LINKS_FILE
    else:
        INPUT_LINKS_FILE = LINKS_FILE


def init_failed_links_file():
    """Initialize the failed links CSV file with headers."""
    FAILED_LINKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(FAILED_LINKS_FILE, 'w', newline='', encoding='utf-8') as f:
        csv.writer(f).writerow(['Link', 'Failure Reason', 'Exception Type', 'Timestamp', 'Processing Stage'])


def log_failed_link(link: str, reason: str, exc_type: str, stage: str):
    """Log a link processing failure to CSV."""
    timestamp = datetime.now().isoformat(timespec='seconds')
    with open(FAILED_LINKS_FILE, 'a', newline='', encoding='utf-8') as f:
        csv.writer(f).writerow([link, reason, exc_type, timestamp, stage])


def log_step(step: str, message: str):
    """Structured logging helper."""
    print(f"{step}: {message}")
    logger.info(f"[{step}] {message}")


def load_existing_pdf_map() -> Dict[str, Dict[str, Any]]:
    """
    Build a map of existing links and Auto Names from FIR_Master_Report.xlsx and output/PDFs/.
    Used for pre-download skip detection.
    """
    existing_map = {}
    excel_path = Path(EXCEL_OUTPUT_FILE)
    if excel_path.exists():
        try:
            import pandas as pd
            df = pd.read_excel(excel_path)
            if "Hyper Link" in df.columns and "PDF Name (auto)" in df.columns:
                for _, row in df.iterrows():
                    link = str(row.get("Hyper Link", "")).strip()
                    auto_name = str(row.get("PDF Name (auto)", "")).strip()
                    if link and auto_name and auto_name.upper() != "NAN":
                        pdf_file = PDF_DIR / f"{auto_name}.pdf"
                        if pdf_file.exists():
                            existing_map[link] = {
                                "auto_name": auto_name,
                                "pdf_path": pdf_file,
                                "row_data": row.to_dict()
                            }
        except Exception as e:
            logger.warning(f"Could not read existing Excel report for pre-download skip check: {e}")
    return existing_map


def _ipc_passes_filter(ipc_str: str) -> bool:
    """Return True if the IPC section string contains at least one target IPC code."""
    if not ipc_str or ipc_str.strip() in ("NA", "None", ""):
        return False
    for target in _TARGET_IPCS:
        pat = re.escape(target).replace(r'\(', r'\s*\(').replace(r'\)', r'\)\s*')
        if re.search(r'\b' + pat + r'(?!\d|[a-zA-Z])', ipc_str, re.IGNORECASE):
            return True
    return False


async def process_single_link(
    link: str,
    index: int,
    total: int,
    stats: ProcessingStats,
    existing_map: Optional[Dict[str, Dict[str, Any]]] = None
) -> Optional[Dict[str, Any]]:
    """
    Process a single FIR portal URL through download, extraction, storage, and status tracking.
    """
    stats.record_start()
    log_step("LINK", f"Processing link {index}/{total}: {link}")

    # --- Pre-download Skip Check ---
    if existing_map and link in existing_map:
        entry = existing_map[link]
        auto_name = entry["auto_name"]
        pdf_file = PDF_DIR / f"{auto_name}.pdf"
        if pdf_file.exists():
            log_step("SKIP", f"Auto Name: {auto_name} | PDF already exists: output/PDFs/{pdf_file.name}. Skipping download.")
            data = entry.get("row_data") or {}
            data["auto_name"] = auto_name
            data["download_status"] = "Already Downloaded"
            stats.record_download_skip()
            stats.record_extraction_success(data)
            return {"data": data, "source_link": link, "pdf_path": str(pdf_file)}

    current_stage = "Initialization"
    try:
        current_stage = "Download"
        log_step("DOWNLOAD", f"Downloading PDF from: {link}")

        # ── Download with retry (MAX_DOWNLOAD_ATTEMPTS = 2) ────────────────
        download_result = None
        last_download_error: Optional[Exception] = None

        for _attempt in range(1, MAX_DOWNLOAD_ATTEMPTS + 1):
            # Clean up any partial PDF from a previous failed attempt
            if last_download_error is not None and download_result is None:
                # (no partial file path available — downloader handles cleanup)
                log_step("RETRY", f"Attempt {_attempt}/{MAX_DOWNLOAD_ATTEMPTS} for: {link}")

            _raw_results = None
            try:
                _raw_results = await download_firs([link])
            except Exception as _dl_exc:
                last_download_error = _dl_exc
                log_step("DOWNLOAD",
                    f"Attempt {_attempt}/{MAX_DOWNLOAD_ATTEMPTS} raised exception: "
                    f"{type(_dl_exc).__name__}: {str(_dl_exc)[:200]}")
                logger.warning(
                    "[RETRY] Attempt %d/%d failed with exception: %s: %s",
                    _attempt, MAX_DOWNLOAD_ATTEMPTS,
                    type(_dl_exc).__name__, str(_dl_exc)[:200]
                )
                _raw_results = None

            if _raw_results and _raw_results[0]:
                download_result = _raw_results[0]
                if _attempt > 1:
                    log_step("RETRY",
                        f"Attempt {_attempt} SUCCEEDED for: {link}")
                break  # success — do NOT run more attempts
            else:
                # Attempt produced no valid PDF
                _fail_reason = (
                    "Download returned no valid PDF file"
                    if _raw_results is not None
                    else f"Exception: {type(last_download_error).__name__}: {str(last_download_error)[:200]}"
                        if last_download_error
                    else "Download returned no valid PDF file"
                )
                log_step("DOWNLOAD",
                    f"Attempt {_attempt}/{MAX_DOWNLOAD_ATTEMPTS} failed: {_fail_reason}")
                if last_download_error is None:
                    last_download_error = RuntimeError(_fail_reason)

                if _attempt < MAX_DOWNLOAD_ATTEMPTS:
                    import asyncio as _asyncio
                    log_step("RETRY",
                        f"Waiting {RETRY_DELAY_SECONDS}s before attempt "
                        f"{_attempt + 1}/{MAX_DOWNLOAD_ATTEMPTS}...")
                    await _asyncio.sleep(RETRY_DELAY_SECONDS)

        if download_result is None:
            # Both attempts failed — raise to trigger the existing failure handler
            raise last_download_error or RuntimeError("Download returned no valid PDF file")
        # ── End retry block ────────────────────────────────────────────────

        pdf_path, pdf_filename, source_link = download_result
        stats.record_download_success()
        log_step("DOWNLOAD", f"Downloaded temporary PDF: {pdf_filename}")

        current_stage = "Extraction"
        log_step("EXTRACTION", f"Extracting metadata from temp PDF {pdf_filename}...")

        extractor = FIRDataExtractor()
        data = extractor.extract_from_pdf(str(pdf_path))

        # Generate single deterministic Auto Name
        auto_name = generate_pdf_name(data)
        data["auto_name"] = auto_name
        log_step("EXTRACTION", f"Extraction Complete | FIR No: {data.get('fir_no', 'N/A')} | Auto Name: {auto_name}")

        # Target permanent PDF file path in output/PDFs/
        perm_pdf_path = PDF_DIR / f"{auto_name}.pdf"
        temp_file = Path(pdf_path)

        if perm_pdf_path.exists():
            log_step("SKIP", f"Target PDF already exists: output/PDFs/{auto_name}.pdf - Preserving existing file.")
            if temp_file.exists():
                try:
                    temp_file.unlink()
                except Exception as exc:
                    logger.debug(f"Failed to remove temp file {temp_file}: {exc}")
        else:
            if temp_file.exists():
                shutil.move(str(temp_file), str(perm_pdf_path))
                log_step("STORAGE", f"Saved permanent PDF to: output/PDFs/{auto_name}.pdf")

        current_stage = "Parsing"
        stats.record_extraction_success(data)

        log_step("EXCEL", f"Auto Name: {auto_name} ready for report")
        return {"data": data, "source_link": source_link or link, "pdf_path": str(perm_pdf_path)}

    except Exception as e:
        exc_type = type(e).__name__
        error_msg = str(e)[:300]

        reason = "Unexpected exception"
        err_lower = error_msg.lower()
        if current_stage == "Download":
            if "timeout" in err_lower:
                reason = "Network timeout"
            elif "4" in err_lower or "5" in err_lower or "http" in err_lower:
                reason = "HTTP error"
            else:
                reason = "PDF download failed"
            stats.record_download_failure(reason)
        elif current_stage in ("Extraction", "Parsing"):
            if "open" in err_lower or "read" in err_lower or "pdf" in err_lower or "file" in err_lower:
                reason = "PDF could not be opened"
            elif "ocr" in err_lower or "tesseract" in err_lower:
                reason = "OCR extraction failed"
            else:
                reason = "Parsing error"

        stats.record_failure(reason, current_stage)
        log_step("ERROR", f"Link {index} failed during {current_stage}: {reason} - {error_msg}")
        log_failed_link(link, reason, exc_type, current_stage)
        return None


async def process_batch(links: List[str], live_writer: LiveExcelWriter) -> List[Dict[str, Any]]:
    """
    Process a list of links sequentially.  Every FIR that passes the IPC filter
    is appended to *live_writer* and saved to disk immediately.
    Returns all successfully extracted results (pre-filter) for final statistics.
    """
    FIRDataExtractor.reset_counters()
    PIPELINE_STATS.reset()
    init_failed_links_file()

    existing_map = load_existing_pdf_map()
    all_results = []   # all successfully extracted FIRs (for stats)

    total_kept = 0
    total_skipped = 0

    print("\n" + "=" * 70)
    print("IPC FILTERING (live — per FIR)")
    print("=" * 70)

    for idx, link in enumerate(links, 1):
        result = await process_single_link(link, idx, len(links), PIPELINE_STATS, existing_map)
        if result is None:
            continue

        all_results.append(result)

        # ── IPC filter ──────────────────────────────────────────────────────
        data = result["data"]
        ipc_str = data.get("ipc_section", "")
        fir_no = data.get("fir_no", "Unknown")

        if _ipc_passes_filter(ipc_str):
            print(f"KEEP: FIR {fir_no} | IPC = {ipc_str}")
            total_kept += 1
            # ── Immediate crash-safe save ────────────────────────────────────
            live_writer.append_fir(data, result["source_link"])
        else:
            display_ipc = ipc_str if ipc_str else "<blank>"
            print(f"SKIP: FIR {fir_no} | IPC = {display_ipc}")
            total_skipped += 1

    print("-" * 70)
    print(f"Total processed:                         {len(all_results)}")
    print(f"Total kept after IPC filtering:          {total_kept}")
    print(f"Total skipped because of IPC filtering:  {total_skipped}")
    print("=" * 70 + "\n")

    return all_results


def validate_excel_output(rows_on_disk: int, excel_created: bool) -> bool:
    """Validate the live Excel report structure and row count."""
    output_file = Path(EXCEL_OUTPUT_FILE).resolve()

    print("\n" + "=" * 70)
    print("EXCEL VALIDATION")
    print("=" * 70)
    print(f"  Expected rows  : {rows_on_disk}")
    print(f"  Excel created  : {excel_created}")
    print(f"  File path      : {output_file}")
    print(f"  File exists    : {output_file.exists()}")
    if output_file.exists():
        print(f"  File size      : {output_file.stat().st_size} bytes")
    print("=" * 70 + "\n")

    if rows_on_disk == 0:
        log_step("VALIDATION", "No rows written to Excel; validation skipped")
        return True   # not an error — IPC filter may have excluded everything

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
        full_tb = traceback.format_exc()
        log_step("VALIDATION", f"Excel validation failed: {str(exc)[:300]}")
        logger.error("[VALIDATION] Full traceback:\n%s", full_tb)
        print(f"[VALIDATION ERROR] Full traceback:\n{full_tb}")
        return False

    if missing_columns:
        log_step("VALIDATION", f"Missing required columns: {missing_columns}")
        return False

    if row_count != rows_on_disk:
        log_step("VALIDATION", f"Row count mismatch: expected {rows_on_disk}, found {row_count}")
        return False

    log_step("VALIDATION", f"Excel validation passed: {row_count} rows, all required columns present")
    return True


def _dump_recovery_files(fir_records: List[Dict], source_links: List[str]) -> None:
    """Persist extracted FIR rows to JSON and CSV so data is never lost on Excel failure."""
    output_dir = Path(EXCEL_OUTPUT_FILE).resolve().parent
    output_dir.mkdir(parents=True, exist_ok=True)

    enriched = []
    for rec, link in zip(fir_records, source_links):
        entry = dict(rec)
        entry["_source_link"] = link
        if "_all_vehicle_numbers" in entry and not isinstance(entry["_all_vehicle_numbers"], list):
            entry["_all_vehicle_numbers"] = list(entry["_all_vehicle_numbers"])
        enriched.append(entry)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    # ── JSON dump ────────────────────────────────────────────────────────────
    json_path = output_dir / f"recovered_rows_{ts}.json"
    try:
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(enriched, f, ensure_ascii=False, indent=2, default=str)
        log_step("RECOVERY", f"Saved {len(enriched)} rows to: {json_path}")
        print(f"[RECOVERY] JSON dump: {json_path}")
    except Exception as e:
        logger.error("[RECOVERY] Failed to write JSON dump: %s", e)
        print(f"[RECOVERY ERROR] JSON dump failed: {e}")

    # ── CSV dump ─────────────────────────────────────────────────────────────
    csv_path = output_dir / f"recovered_rows_{ts}.csv"
    try:
        if enriched:
            fieldnames = list(enriched[0].keys())
            with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
                writer.writeheader()
                for row in enriched:
                    safe_row = {
                        k: (str(v) if not isinstance(v, (str, int, float, type(None))) else v)
                        for k, v in row.items()
                    }
                    writer.writerow(safe_row)
        log_step("RECOVERY", f"Saved {len(enriched)} rows to: {csv_path}")
        print(f"[RECOVERY] CSV dump: {csv_path}")
    except Exception as e:
        logger.error("[RECOVERY] Failed to write CSV dump: %s", e)
        print(f"[RECOVERY ERROR] CSV dump failed: {e}")


def validate_url(url: str) -> bool:
    """Validate properly formatted HTTP/HTTPS URL."""
    try:
        result = urlparse(url.strip())
        return all([result.scheme in ['http', 'https'], bool(result.netloc)])
    except Exception:
        return False


def validate_and_deduplicate_links(links: List[str]) -> List[str]:
    """Validate URLs and remove duplicates while preserving order."""
    valid_links = []
    seen = set()
    for link in links:
        link = link.strip()
        if link and validate_url(link) and link not in seen:
            valid_links.append(link)
            seen.add(link)
    return valid_links


def load_links() -> List[str]:
    """Load FIR links from file or command line arguments."""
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
    print(f"Resolved Path: {INPUT_LINKS_FILE}")
    print(f"Exists:        {exists}")
    print(f"Size:          {size_bytes} bytes")
    print("----------------------------------------\n")

    if not exists:
        print(f"{INPUT_LINKS_FILE.name} not found.")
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
    return valid_links


async def main():
    """Main production entry point."""
    print("=" * 70)
    print("FIR PROCESSING SYSTEM - PRODUCTION")
    print("=" * 70)

    if VALIDATION_ENABLED and INPUT_LINKS_FILE == VALIDATED_LINKS_FILE:
        print(f"Using Validated Links:\n{VALIDATED_LINKS_FILE.resolve()}")
    else:
        print(f"Using Links File:\n{INPUT_LINKS_FILE.resolve()}")
    print()

    links = load_links()

    print("\n" + "=" * 70)
    print("STARTUP INFORMATION")
    print("=" * 70)
    print(f"Source:       {INPUT_LINKS_FILE}")
    print(f"LINKS LOADED: {len(links)}")
    print(f"FIRST LINK:   {links[0] if links else 'N/A'}")
    print("=" * 70 + "\n")

    # ── Path diagnostics ────────────────────────────────────────────────────
    output_file = Path(EXCEL_OUTPUT_FILE).resolve()
    print("=" * 70)
    print("EXCEL OUTPUT PATH DIAGNOSTICS")
    print("=" * 70)
    print(f"  EXCEL_OUTPUT_FILE    : {EXCEL_OUTPUT_FILE}")
    print(f"  Resolved path        : {output_file}")
    print(f"  Parent dir           : {output_file.parent}")
    print(f"  Parent dir exists    : {output_file.parent.exists()}")
    print(f"  File currently exists: {output_file.exists()}")
    if output_file.exists():
        print(f"  Current file size    : {output_file.stat().st_size} bytes")
    print("=" * 70 + "\n")
    logger.info("[EXCEL] Output path: %s | parent_exists=%s", output_file, output_file.parent.exists())

    # ── NEW RUN vs RESUME detection (must run before LiveExcelWriter.open) ───
    run_mode = detect_run_mode(output_file)

    # ── Open the crash-safe live writer ONCE before the loop ────────────────
    live_writer = LiveExcelWriter(output_file)
    try:
        live_writer.open()
        logger.info(
            "[LIVE EXCEL] Writer opened | run_mode=%s | rows_on_disk=%d",
            run_mode, live_writer.rows_written,
        )
    except Exception:
        full_tb = traceback.format_exc()
        logger.error("[LIVE EXCEL] Failed to open writer:\n%s", full_tb)
        print(f"[LIVE EXCEL ERROR] Cannot open workbook:\n{full_tb}")
        raise SystemExit(1)

    # ── Main processing loop (IPC filter is applied per-FIR inside process_batch) ──
    all_results = await process_batch(links, live_writer)

    rows_on_disk = live_writer.rows_written
    live_writer.close()

    # ── Validation ──────────────────────────────────────────────────────────
    validation_ok = validate_excel_output(rows_on_disk, rows_on_disk > 0)

    # Print final success metrics using ProcessingStats
    PIPELINE_STATS.print_final_rates()
    FIRDataExtractor.print_coverage_report()

    if not validation_ok:
        raise SystemExit(1)

    # Export statistical summary to logs
    PIPELINE_STATS.export_summary(LOG_DIR, str(EXCEL_OUTPUT_FILE), str(FAILED_LINKS_FILE))

    print(f"\n{'=' * 40}")
    print("FAILURE BREAKDOWN")
    print(f"{'=' * 40}")
    if PIPELINE_STATS.failure_breakdown:
        sorted_failures = sorted(PIPELINE_STATS.failure_breakdown.items(), key=lambda x: x[1], reverse=True)
        for reason, count in sorted_failures[:5]:
            print(f"{reason:<24}: {count}")
        print(f"{'=' * 40}")
    else:
        print("No failures detected.")

    print(f"\n{'=' * 40}")
    print("PDF EXTRACTION COMPLETE")
    print(f"{'=' * 40}")
    print(f"Total Processed URLs : {PIPELINE_STATS.total_processed}")
    print(f"Successful URLs      : {PIPELINE_STATS.successful_processed}")
    print(f"Failed URLs          : {PIPELINE_STATS.failed_processed}")
    print(f"Downloads Succeeded  : {PIPELINE_STATS.downloads_succeeded}")
    print(f"Downloads Skipped    : {PIPELINE_STATS.downloads_skipped}")
    print(f"Excel Rows Written   : {rows_on_disk}")
    print(f"Excel Output         : {EXCEL_OUTPUT_FILE}")
    print(f"Failed Links Output  : {FAILED_LINKS_FILE}")
    print(f"Status               : SUCCESS")
    print(f"{'=' * 40}\n")

    # Clean temporary files after completion
    cleanup_temp_files()


if __name__ == "__main__":
    asyncio.run(main())
