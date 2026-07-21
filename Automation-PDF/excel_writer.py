"""
Excel report generation.
"""
import logging
from pathlib import Path
from typing import Dict, List

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from calculations import calculate_delay_days, format_date_for_excel
from config import EXCEL_COLUMNS, EXCEL_OUTPUT_FILE
from pdf_namer import generate_pdf_name

logger = logging.getLogger(__name__)


def _safe_string(data: Dict, key: str) -> str:
    value = data.get(key, "")
    return "" if value is None else str(value).strip()


def _excel_fir_no(fir_data: Dict) -> str:
    fir_no = _safe_string(fir_data, "fir_no")
    if "/" in fir_no:
        return fir_no

    fir_number = _safe_string(fir_data, "fir_number") or fir_no
    year = _safe_string(fir_data, "year")
    if fir_number and year:
        return f"{fir_number}/{year}"
    return fir_number


class ExcelReportWriter:
    """Creates and manages Excel reports."""

    def __init__(self, output_file: Path = None):
        self.output_file = output_file or EXCEL_OUTPUT_FILE
        self.output_file.parent.mkdir(exist_ok=True)
        self.rows = []

    def add_fir_row(self, fir_data: Dict, source_link: str, row_number: int = None) -> None:
        try:
            fir_date = _safe_string(fir_data, "fir_date")
            accident_date = _safe_string(fir_data, "accident_date")
            delay_days = calculate_delay_days(fir_date, accident_date)

            import re
            contents = _safe_string(fir_data, "first_information_contents")
            if contents:
                contents = re.sub(r"\s*\n\s*", " ", contents)
                contents = re.sub(r"\s{2,}", " ", contents)
                contents = contents.strip()

            row = {
                "No.": row_number or len(self.rows) + 1,
                "Court Name": _safe_string(fir_data, "court_name"),
                "Police Station Name": _safe_string(fir_data, "police_station_name"),
                "FIR No.": _excel_fir_no(fir_data),
                "Vehicle Number": _safe_string(fir_data, "vehicle_number") or "NA",
                "IPC Under Section": _safe_string(fir_data, "ipc_section"),
                "FIR Date": format_date_for_excel(fir_date),
                "accident date": format_date_for_excel(accident_date),
                # New fields: accident time (Point 3)
                "Accident Time From": _safe_string(fir_data, "accident_time_from"),
                "Accident Time To": _safe_string(fir_data, "accident_time_to"),
                "Delay Day": delay_days if delay_days is not None else "",
                "Hyper Link": source_link or "",
                "PDF Name (auto)": fir_data.get("auto_name") or generate_pdf_name(fir_data),
                "thana": _safe_string(fir_data, "police_station_name"),
                "dist": _safe_string(fir_data, "court_name"),
                # --- New fields: complainant / IO ---
                "Complainant Name": _safe_string(fir_data, "complainant_informant_name"),
                "Complainant Mobile": _safe_string(fir_data, "complainant_mobile"),
                "First Information Contents": contents,
                "IO Name": _safe_string(fir_data, "io_name"),
                "IO Rank": _safe_string(fir_data, "io_rank"),
                "IO Badge No": _safe_string(fir_data, "io_badge_no"),
                # Helper key: full vehicle list for dynamic columns (removed before DataFrame)
                "_all_vehicle_numbers": fir_data.get("all_vehicle_numbers") or [],
            }

            self.rows.append(row)
            logger.info("Added FIR row: %s", fir_data.get("fir_no", "UNKNOWN"))
        except Exception as exc:
            logger.error("Error adding FIR row: %s", exc)

    def create_excel_report(self) -> bool:
        try:
            if not self.rows:
                logger.warning("No FIR data to write to Excel")
                return False

            # ── Dynamic Vehicle Number columns ────────────────────────────────
            # First, process and clean the extra vehicles for each row
            all_rows_extra_vehicles = []
            for row in self.rows:
                all_vehicles = row.pop("_all_vehicle_numbers", []) or []
                prim = row.get("Vehicle Number", "")
                prim_clean = prim.strip() if prim else ""
                
                seen = set()
                unique_extra = []
                for v in all_vehicles:
                    v_clean = str(v).strip()
                    if not v_clean or v_clean.upper() in ("", "NA", "NONE"):
                        continue
                    if v_clean.upper() == prim_clean.upper():
                        continue
                    if v_clean.upper() not in seen:
                        seen.add(v_clean.upper())
                        unique_extra.append(v_clean)
                
                all_rows_extra_vehicles.append(unique_extra)

            # Determine the maximum number of extra vehicles across all rows
            max_extra = max(
                (len(extra) for extra in all_rows_extra_vehicles),
                default=0,
            )

            # Build dynamic column headers: "Vehicle Number 2", "Vehicle Number 3", ...
            extra_vehicle_cols = [
                f"Vehicle Number {i}" for i in range(2, max_extra + 2)
            ]

            # Expand each row with the dynamic vehicle values
            for row, extra_list in zip(self.rows, all_rows_extra_vehicles):
                for idx, col_name in enumerate(extra_vehicle_cols):
                    row[col_name] = extra_list[idx] if idx < len(extra_list) else ""

            # ── Build the column list with dynamic vehicle columns injected ──
            from config import EXCEL_COLUMNS
            base_cols = list(EXCEL_COLUMNS)
            if extra_vehicle_cols:
                try:
                    vn_pos = base_cols.index("Vehicle Number")
                    for offset, col in enumerate(extra_vehicle_cols, start=1):
                        base_cols.insert(vn_pos + offset, col)
                except ValueError:
                    base_cols.extend(extra_vehicle_cols)

            df = pd.DataFrame(self.rows)
            df = df.reindex(columns=base_cols, fill_value="")

            logger.info("Writing %d FIR records to Excel", len(self.rows))
            df.to_excel(self.output_file, sheet_name="FIR Report", index=False)
            self._format_excel(self.output_file, extra_vehicle_cols=extra_vehicle_cols)

            logger.info("Excel report created successfully: %s", self.output_file)
            return True
        except Exception as exc:
            logger.error("Error creating Excel report: %s", exc)
            return False

    def _format_excel(self, excel_file: Path, extra_vehicle_cols: list = None) -> None:
        try:
            workbook = load_workbook(excel_file)
            worksheet = workbook.active

            header_fill = PatternFill(start_color="FFF200", end_color="FFF200", fill_type="solid")
            header_font = Font(color="000000", bold=True, size=11)
            header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell_alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            border = Border(
                left=Side(style="thin"),
                right=Side(style="thin"),
                top=Side(style="thin"),
                bottom=Side(style="thin"),
            )

            for cell in worksheet[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = header_alignment
                cell.border = border

            for row in worksheet.iter_rows(min_row=2, max_row=worksheet.max_row):
                for cell in row:
                    cell.border = border
                    cell.alignment = cell_alignment

            target_widths = {
                "No.": 5,
                "Court Name": 16,
                "Police Station Name": 18,
                "FIR No.": 14,
                "Vehicle Number": 16,
                "IPC Under Section": 16,
                "FIR Date": 12,
                "accident date": 12,
                "Accident Time From": 10,
                "Accident Time To": 10,
                "Delay Day": 10,
                "Hyper Link": 12,
                "PDF Name (auto)": 42,
                "thana": 14,
                "dist": 14,
                "Complainant Name": 28,
                "Complainant Mobile": 18,
                "First Information Contents": 120,
                "IO Name": 24,
                "IO Rank": 18,
                "IO Badge No": 14,
            }

            header_vals = {cell.value: cell.column_letter for cell in worksheet[1]}
            
            # Apply dynamic vehicle columns
            if extra_vehicle_cols:
                for col_name in extra_vehicle_cols:
                    if col_name not in target_widths:
                        target_widths[col_name] = 16

            for header_name, width in target_widths.items():
                col_letter = header_vals.get(header_name)
                if col_letter:
                    worksheet.column_dimensions[col_letter].width = width

            worksheet.row_dimensions[1].height = 34
            worksheet.freeze_panes = "A2"
            worksheet.auto_filter.ref = worksheet.dimensions

            # Determine the column index for 'First Information Contents' dynamically
            fic_col_idx = None
            for cell in worksheet[1]:
                if cell.value == "First Information Contents":
                    fic_col_idx = cell.column - 1  # 0-based index for row tuple
                    break

            for row in worksheet.iter_rows(min_row=2, max_row=worksheet.max_row):
                # Dynamically calculate row height based on content in 'First Information Contents'
                if fic_col_idx is not None and fic_col_idx < len(row):
                    fic_cell = row[fic_col_idx]
                    if fic_cell.value and isinstance(fic_cell.value, str):
                        content_length = len(fic_cell.value)
                        # Approximate lines needed based on column width 120
                        num_lines = (content_length // 120) + 1
                        # Base height 15 points per line, add padding
                        calculated_height = max(15, num_lines * 15)
                        worksheet.row_dimensions[row[0].row].height = calculated_height

                # Hyperlink column: find 'Hyper Link' column dynamically
                if not hasattr(self, '_link_col_idx_cache'):
                    self._link_col_idx_cache = None
                    for hcell in worksheet[1]:
                        if hcell.value == "Hyper Link":
                            self._link_col_idx_cache = hcell.column - 1
                            break
                link_col_idx = self._link_col_idx_cache

                if link_col_idx is not None and link_col_idx < len(row):
                    link_cell = row[link_col_idx]
                    if link_cell.value and isinstance(link_cell.value, str):
                        if link_cell.value.startswith("http"):
                            link_cell.hyperlink = link_cell.value
                            link_cell.value = "FIR"
                            link_cell.font = Font(color="0563C1", underline="single")
                        else:
                            link_cell.value = "FIR"
                            link_cell.font = Font(color="0563C1", underline="single")
                        link_cell.alignment = Alignment(horizontal="center", vertical="center")

            workbook.save(excel_file)
            logger.info("Excel file formatted successfully")
        except Exception as exc:
            logger.error("Error formatting Excel file: %s", exc)

    def get_row_count(self) -> int:
        return len(self.rows)


class BatchExcelWriter:
    """Write multiple FIR records to Excel in batch."""

    def __init__(self, output_file: Path = None):
        self.writer = ExcelReportWriter(output_file)

    def add_multiple_firs(self, fir_records: List[Dict], source_links: List[str]) -> bool:
        if len(fir_records) != len(source_links):
            logger.error("Mismatch: %d FIR records vs %d links", len(fir_records), len(source_links))
            return False

        for idx, (fir_data, link) in enumerate(zip(fir_records, source_links), 1):
            self.writer.add_fir_row(fir_data, link, idx)

        return self.writer.create_excel_report()


def create_fir_excel_report(
    fir_records: List[Dict],
    source_links: List[str],
    output_file: Path = None,
) -> bool:
    writer = BatchExcelWriter(output_file)
    return writer.add_multiple_firs(fir_records, source_links)
