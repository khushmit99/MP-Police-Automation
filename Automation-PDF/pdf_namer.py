"""
PDF Naming System
Generates standardized PDF names based on FIR data
"""
import logging
"""
PDF Naming System
Generates standardized PDF names based on FIR data
"""
import logging
import re
from typing import Dict

logger = logging.getLogger(__name__)


class PDFNamer:
    """Generates standardized PDF names for FIRs"""
    
    @staticmethod
    def _sanitize_part(val: str) -> str:
        if not val:
            return ""
        # Remove invalid filename characters: < > : " / \ | ? *
        val = re.sub(r'[<>:"/\\|?*]', '', str(val))
        val = val.strip()
        # Replace spaces, dashes, dots, or multiple underscores with single underscore
        val = re.sub(r'[\s\-.]+', '_', val)
        val = re.sub(r'_+', '_', val)
        return val.strip('_').upper()

    @staticmethod
    def generate_pdf_name(fir_data: Dict) -> str:
        """
        Generate standardized PDF Auto Name using FIR data
        
        Format: MP_<DISTRICT>_<POLICE_STATION>_<FIR_NUMBER>_<YEAR>
        Example: MP_BHOPAL_HABIBGANJ_000123_2026
        
        Args:
            fir_data: Dictionary of extracted FIR data
        
        Returns:
            Generated PDF Auto Name string (without .pdf extension)
        """
        try:
            # 1. District
            district_raw = fir_data.get('district') or fir_data.get('court_name') or fir_data.get('dist') or ''
            district = PDFNamer._sanitize_part(district_raw)
            if not district:
                district = "UNKNOWN"

            # 2. Police Station
            ps_raw = fir_data.get('police_station_name') or fir_data.get('thana') or ''
            ps = PDFNamer._sanitize_part(ps_raw)
            if not ps:
                ps = "UNKNOWN"

            # 3. FIR Number and Year
            fir_no_raw = (fir_data.get('fir_no') or '').strip()
            fir_number_raw = (fir_data.get('fir_number') or '').strip()
            year_raw = (fir_data.get('year') or '').strip()

            fir_num = ""
            year = ""

            if "/" in fir_no_raw:
                parts = fir_no_raw.split("/", 1)
                fir_num = parts[0].strip()
                if len(parts) > 1 and not year_raw:
                    year = parts[1].strip()
            else:
                fir_num = fir_no_raw or fir_number_raw

            if not year and year_raw:
                year = year_raw

            # Preserve leading zeros in FIR number
            fir_num = PDFNamer._sanitize_part(fir_num)
            if not fir_num:
                fir_num = "000000"

            year = PDFNamer._sanitize_part(year)
            if not year:
                year = "2026"

            auto_name = f"MP_{district}_{ps}_{fir_num}_{year}"
            logger.info(f"Generated PDF Auto Name: {auto_name}")
            return auto_name

        except Exception as e:
            logger.error(f"Error generating PDF name: {e}")
            return "MP_UNKNOWN_UNKNOWN_000000_2026"
    
    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        return PDFNamer._sanitize_part(filename)
    
    @staticmethod
    def get_short_pdf_name(fir_data: Dict) -> str:
        """
        Get short PDF name (just FIR number)
        """
        fir_no = fir_data.get('fir_no', '').strip()
        return fir_no if fir_no else "UNKNOWN"


def generate_pdf_name(fir_data: Dict) -> str:
    """Helper function to generate PDF name"""
    return PDFNamer.generate_pdf_name(fir_data)


def sanitize_filename(filename: str) -> str:
    """Helper function to sanitize filename"""
    return PDFNamer._sanitize_filename(filename)
