"""BNS/IPC Section Validation for FIR PDFs
Ensures that FIRs contain target BNS sections before processing
"""
import logging
from typing import List, Dict
import pdfplumber

from config import TARGET_BNS_SECTIONS, VALIDATION_MODE, REQUIRED_KEYWORDS
from patterns import find_bns_sections, has_valid_bns_section

logger = logging.getLogger(__name__)


class KeywordValidator:
    """Validates FIR PDFs using BNS section matching"""
    
    def __init__(self, target_sections: List[str] = None, mode: str = None):
        """
        Initialize validator
        
        Args:
            target_sections: List of BNS sections to validate against
            mode: Validation mode - "bns" or "keywords"
        """
        self.target_sections = target_sections or TARGET_BNS_SECTIONS
        self.validation_mode = mode or VALIDATION_MODE
        self.required_keywords = REQUIRED_KEYWORDS  # For legacy mode
    
    def validate_pdf(self, pdf_path: str) -> Dict:
        """
        Validate if PDF contains target BNS sections
        
        Args:
            pdf_path: Path to PDF file
        
        Returns:
            Dictionary with validation result and details
            {
                'valid': bool,
                'mode': str,
                'sections_found': list,
                'reason': str
            }
        """
        try:
            pdf_text = self._extract_text_from_pdf(pdf_path)
            
            if not pdf_text:
                logger.warning(f"No text extracted from PDF: {pdf_path}")
                return {
                    'valid': False,
                    'mode': self.validation_mode,
                    'sections_found': [],
                    'reason': 'No text extracted from PDF'
                }
            
            # Validate based on mode
            if self.validation_mode == "bns":
                return self._validate_bns_sections(pdf_text, pdf_path)
            else:
                return self._validate_keywords(pdf_text, pdf_path)
            
        except Exception as e:
            logger.error(f"Error validating PDF {pdf_path}: {e}")
            return {
                'valid': False,
                'mode': self.validation_mode,
                'sections_found': [],
                'reason': f'Error during validation: {str(e)}'
            }
    
    def _validate_bns_sections(self, pdf_text: str, pdf_path: str) -> Dict:
        """
        Validate using BNS section matching
        
        Args:
            pdf_text: Extracted PDF text
            pdf_path: Path to PDF file
        
        Returns:
            Validation result dictionary
        """
        # Find all valid BNS sections in the PDF
        found_sections = find_bns_sections(pdf_text)
        
        if found_sections:
            section_names = [s["name"] for s in found_sections]
            logger.info(f"PDF {pdf_path} contains BNS sections: {section_names}")
            return {
                'valid': True,
                'mode': 'bns',
                'sections_found': found_sections,
                'reason': f'Contains target BNS sections: {section_names}'
            }
        else:
            logger.warning(f"PDF {pdf_path} does not contain any target BNS sections")
            return {
                'valid': False,
                'mode': 'bns',
                'sections_found': [],
                'reason': 'No target BNS sections found (281, 125(a), 106(1), 324)'
            }
    
    def _validate_keywords(self, pdf_text: str, pdf_path: str) -> Dict:
        """
        Legacy validation using keyword matching
        
        Args:
            pdf_text: Extracted PDF text
            pdf_path: Path to PDF file
        
        Returns:
            Validation result dictionary
        """
        # Check if required keywords are present
        found_keywords = []
        for keyword in self.required_keywords:
            if keyword.lower() in pdf_text.lower():
                found_keywords.append(keyword)
        
        # At least 3 keywords should match for valid FIR
        min_keywords = 3
        if len(found_keywords) >= min_keywords:
            logger.info(f"PDF {pdf_path} validated with keywords: {found_keywords}")
            return {
                'valid': True,
                'mode': 'keywords',
                'sections_found': found_keywords,
                'reason': f'Contains required keywords: {found_keywords}'
            }
        else:
            logger.warning(f"PDF {pdf_path} failed validation. Only found {len(found_keywords)} keywords")
            return {
                'valid': False,
                'mode': 'keywords',
                'sections_found': found_keywords,
                'reason': f'Insufficient keywords found ({len(found_keywords)}/3 minimum)'
            }
    
    def _extract_text_from_pdf(self, pdf_path: str) -> str:
        """
        Extract text from PDF file
        
        Args:
            pdf_path: Path to PDF
        
        Returns:
            Extracted text
        """
        # Use robust extraction logic if available (handles OCR for garbled text)
        # This prevents validation failure on garbled MP Police PDFs
        try:
            from extractor import FIRDataExtractor
            extractor = FIRDataExtractor()
            text = extractor._extract_full_text(pdf_path)
            if text and text.strip():
                return text
        except Exception as e:
            logger.debug(f"Robust text extraction skipped or failed: {e}")

        try:
            full_text = ""
            with pdfplumber.open(pdf_path) as pdf:
                # Extract text from all pages
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        full_text += text + "\n"
            
            return full_text
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            return ""
    
    def validate_multiple_pdfs(self, pdf_paths: List[str]) -> tuple:
        """
        Validate multiple PDFs
        
        Args:
            pdf_paths: List of PDF paths
        
        Returns:
            Tuple of (valid_pdfs_list, invalid_pdfs_dict)
            where valid_pdfs_list = [(path, result_dict), ...]
            and invalid_pdfs_dict = {path: result_dict, ...}
        """
        valid_pdfs = []
        invalid_pdfs = {}
        
        for pdf_path in pdf_paths:
            result = self.validate_pdf(pdf_path)
            if result['valid']:
                valid_pdfs.append((pdf_path, result))
            else:
                invalid_pdfs[pdf_path] = result
        
        logger.info(f"Validation results: {len(valid_pdfs)} valid, {len(invalid_pdfs)} invalid")
        return valid_pdfs, invalid_pdfs


def validate_fir_pdf(pdf_path: str) -> bool:
    """
    Helper function to validate a single FIR PDF
    
    Args:
        pdf_path: Path to PDF
    
    Returns:
        True if valid FIR, False otherwise
    """
    validator = KeywordValidator()
    result = validator.validate_pdf(pdf_path)
    return result['valid']
