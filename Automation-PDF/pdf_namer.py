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
    def generate_pdf_name(fir_data: Dict) -> str:
        """
        Generate PDF name using FIR data
        
        Format: FIR_No thana Police_Station_Name dist Court_Name
        Example: 0233/2026 thana agar dist Agar malva
        
        Args:
            fir_data: Dictionary of extracted FIR data
        
        Returns:
            Generated PDF name
        """
        try:
            fir_no = (fir_data.get('fir_no') or '').strip()
            if not fir_no:
                fir_number = (fir_data.get('fir_number') or '').strip()
                year = (fir_data.get('year') or '').strip()
                fir_no = f"{fir_number}/{year}" if fir_number and year else fir_number
            ps_name = (fir_data.get('police_station_name') or '').strip()
            court_name = (fir_data.get('court_name') or '').strip()
            
            # If essential fields are missing, return empty
            if not fir_no:
                logger.warning("Cannot generate PDF name: missing FIR number")
                return ""
            
            # Build name parts
            name_parts = []
            
            # Add FIR number
            name_parts.append(fir_no)
            
            # Add thana keyword and police station
            if ps_name:
                name_parts.append(f"thana {ps_name}")
            
            # Add dist keyword and court/district
            if court_name:
                name_parts.append(f"dist {court_name}")
            
            # Join with spaces
            pdf_name = " ".join(name_parts)
            
            # Clean special characters but keep slashes and essential characters
            pdf_name = PDFNamer._sanitize_filename(pdf_name)
            
            logger.info(f"Generated PDF name: {pdf_name}")
            return pdf_name
            
        except Exception as e:
            logger.error(f"Error generating PDF name: {e}")
            return ""
    
    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        """
        Sanitize filename for filesystem compatibility
        
        Args:
            filename: Raw filename
        
        Returns:
            Sanitized filename
        """
        # Replace problematic characters with underscore
        # But keep alphanumeric, spaces, slashes, hyphens, underscores
        filename = re.sub(r'[<>:"|?*\\]', '_', filename)
        
        # Remove trailing periods and spaces
        filename = filename.rstrip('. ')
        
        # Replace multiple spaces with single space
        filename = re.sub(r'\s+', ' ', filename)
        
        return filename.strip()
    
    @staticmethod
    def get_short_pdf_name(fir_data: Dict) -> str:
        """
        Get short PDF name (just FIR number)
        
        Args:
            fir_data: Dictionary of extracted FIR data
        
        Returns:
            Short PDF name
        """
        fir_no = fir_data.get('fir_no', '').strip()
        return fir_no if fir_no else "UNKNOWN"


def generate_pdf_name(fir_data: Dict) -> str:
    """
    Helper function to generate PDF name
    
    Args:
        fir_data: FIR data dictionary
    
    Returns:
        Generated PDF name
    """
    return PDFNamer.generate_pdf_name(fir_data)


def sanitize_filename(filename: str) -> str:
    """
    Helper function to sanitize filename
    
    Args:
        filename: Raw filename
    
    Returns:
        Sanitized filename
    """
    return PDFNamer._sanitize_filename(filename)
