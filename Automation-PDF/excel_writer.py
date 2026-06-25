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
                "Delay Day": delay_days if delay_days is not None else "",
                "Hyper Link": source_link or "",
                "PDF Name (auto)": generate_pdf_name(fir_data),
                "thana": _safe_string(fir_data, "police_station_name"),
                "dist": _safe_string(fir_data, "court_name"),
                # --- New fields: complainant / IO ---
                "Complainant Name": _safe_string(fir_data, "complainant_informant_name"),
                "Complainant Mobile": _safe_string(fir_data, "complainant_mobile"),
                "First Information Contents": contents,
                "IO Name": _safe_string(fir_data, "io_name"),
                "IO Rank": _safe_string(fir_data, "io_rank"),
                "IO Badge No": _safe_string(fir_data, "io_badge_no"),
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

            df = pd.DataFrame(self.rows)
            df = df.reindex(columns=EXCEL_COLUMNS, fill_value="")

            logger.info("Writing %d FIR records to Excel", len(self.rows))
            df.to_excel(self.output_file, sheet_name="FIR Report", index=False)
            self._format_excel(self.output_file)

            logger.info("Excel report created successfully: %s", self.output_file)
            return True
        except Exception as exc:
            logger.error("Error creating Excel report: %s", exc)
            return False

    def _format_excel(self, excel_file: Path) -> None:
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

            column_widths = {
                "A": 5,
                "B": 16,
                "C": 18,
                "D": 14,
                "E": 16,
                "F": 16,
                "G": 12,
                "H": 12,
                "I": 10,
                "J": 12,
                "K": 42,
                "L": 14,
                "M": 14,
                # New columns N–S
                "N": 28,
                "O": 18,
                "P": 120,
                "Q": 24,
                "R": 18,
                "S": 14,
            }
            for col_letter, width in column_widths.items():
                worksheet.column_dimensions[col_letter].width = width

            worksheet.row_dimensions[1].height = 34
            worksheet.freeze_panes = "A2"
            worksheet.auto_filter.ref = worksheet.dimensions

            for row in worksheet.iter_rows(min_row=2, max_row=worksheet.max_row):
                # Dynamically calculate row height based on content in 'First Information Contents' (column P, index 15)
                fic_cell = row[15]
                if fic_cell.value and isinstance(fic_cell.value, str):
                    content_length = len(fic_cell.value)
                    # Approximate lines needed based on column width 120
                    num_lines = (content_length // 120) + 1
                    # Base height 15 points per line, add padding
                    calculated_height = max(15, num_lines * 15)
                    worksheet.row_dimensions[row[0].row].height = calculated_height

                link_cell = row[9]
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
