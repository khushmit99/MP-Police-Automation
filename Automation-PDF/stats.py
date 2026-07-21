"""
Processing Statistics Module for MP Police Automation Pipeline.
Centralizes all pipeline metrics, field success rates, and failure tracking.
Eliminates scattered global variables.
"""

import collections
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class ProcessingStats:
    """Central statistics manager for FIR processing pipeline."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Reset all counters and trackers."""
        self.total_processed = 0
        self.successful_processed = 0
        self.failed_processed = 0
        self.downloads_succeeded = 0
        self.downloads_failed = 0
        self.downloads_skipped = 0
        self.extraction_success = 0
        self.extraction_failed = 0

        self.success_tracker = {
            "fir_no": 0,
            "ipc": 0,
            "fir_date": 0,
            "accident_date": 0,
            "vehicle_number": 0,
            "court_name": 0,
            "police_station_name": 0,
            "district": 0,
        }
        self.failure_breakdown = collections.defaultdict(int)

    def record_start(self):
        """Increment total processed link counter."""
        self.total_processed += 1

    def record_download_success(self):
        """Record successful download."""
        self.downloads_succeeded += 1

    def record_download_failure(self, reason: str = "PDF download failed"):
        """Record download failure."""
        self.downloads_failed += 1

    def record_download_skip(self):
        """Record skipped download."""
        self.downloads_skipped += 1

    def record_extraction_success(self, data: Dict[str, Any]):
        """Record successful extraction and update field success trackers."""
        self.successful_processed += 1
        self.extraction_success += 1

        if data.get("fir_no"):
            self.success_tracker["fir_no"] += 1
        if data.get("ipc_section"):
            self.success_tracker["ipc"] += 1
        if data.get("fir_date"):
            self.success_tracker["fir_date"] += 1
        if data.get("accident_date"):
            self.success_tracker["accident_date"] += 1
        if data.get("vehicle_number"):
            self.success_tracker["vehicle_number"] += 1
        if data.get("court_name"):
            self.success_tracker["court_name"] += 1
            self.success_tracker["district"] += 1
        if data.get("police_station_name"):
            self.success_tracker["police_station_name"] += 1

    def record_failure(self, reason: str, stage: str = "General"):
        """Record processing failure reason."""
        self.failed_processed += 1
        self.extraction_failed += 1
        self.failure_breakdown[reason] += 1

    def print_final_rates(self):
        """Print formatted field success rates."""
        print("\n" + "=" * 70)
        print("PRODUCTION RUN - FINAL FIELD SUCCESS RATES")
        print("=" * 70)
        print(f"Total successful links: {self.successful_processed}")

        display = {
            "fir_no": "FIR No",
            "ipc": "IPC",
            "fir_date": "FIR Date",
            "accident_date": "Accident Date",
            "vehicle_number": "Vehicle Number",
            "court_name": "Court Name",
            "police_station_name": "Police Station",
            "district": "District",
        }

        for key, count in self.success_tracker.items():
            rate = (count / self.successful_processed * 100) if self.successful_processed > 0 else 0.0
            label = display.get(key, key)
            print(f"  {label:<20}: {count}/{self.successful_processed} ({rate:.1f}%)")

        print("=" * 70)

    def export_summary(self, log_dir: Path, excel_output_path: str, failed_links_path: str) -> Dict[str, Any]:
        """Write summary JSON and CSV files to log directory."""
        summary_csv_path = log_dir / "failure_summary.csv"
        if self.failure_breakdown:
            import csv
            sorted_failures = sorted(self.failure_breakdown.items(), key=lambda item: item[1], reverse=True)
            with open(summary_csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Failure Reason", "Count"])
                for reason, count in sorted_failures:
                    writer.writerow([reason, count])

        pdf_stats = {
            "total_processed_urls": self.total_processed,
            "successful_urls": self.successful_processed,
            "failed_urls": self.failed_processed,
            "downloads_succeeded": self.downloads_succeeded,
            "downloads_failed": self.downloads_failed,
            "downloads_skipped": self.downloads_skipped,
            "success_rate_percent": round((self.successful_processed / self.total_processed * 100), 2) if self.total_processed else 0.0,
            "failure_rate_percent": round((self.failed_processed / self.total_processed * 100), 2) if self.total_processed else 0.0,
            "excel_output_path": str(Path(excel_output_path).resolve()),
            "failed_links_output_path": str(Path(failed_links_path).resolve()),
            "failure_summary_output_path": str(summary_csv_path.resolve()) if self.failure_breakdown else None,
        }

        with open(log_dir / "pdf_run_stats.json", "w", encoding="utf-8") as f:
            json.dump(pdf_stats, f, indent=2)

        return pdf_stats
