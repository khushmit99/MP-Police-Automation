"""
HTML-based FIR data extraction from MP Police portal
Extracts data directly from HTML page content without PDF download
"""
import logging
import re
import asyncio
import os
from typing import Dict, List, Tuple, Optional

from bs4 import BeautifulSoup

from patterns import (
    normalize_digits, find_ipc_sections, find_all_vehicle_numbers,
    normalize_extracted_value
)

try:
    import pytesseract
    from PIL import Image
    import io
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

logger = logging.getLogger(__name__)


class HTMLFIRDataExtractor:
    """Extracts FIR data directly from HTML page content"""

    def __init__(self):
        self.page1_ocr_text = ""

    def _parse_html_content(self, html: str, source_url: str) -> Dict:
        """Parse HTML and extract FIR data fields"""
        soup = BeautifulSoup(html, 'html.parser')

        full_text = self._get_text_content(soup)

        data = {
            'source_link': source_url,
            'fir_number': self._extract_fir_number(full_text),
            'year': self._extract_year(full_text),
            'fir_no': '',
            'court_name': '',
            'police_station_name': '',
            'ipc_section': self._extract_ipc_section(full_text),
            'fir_date': self._extract_fir_date(full_text),
            'accident_date': self._extract_accident_date(full_text),
            'vehicle_number': self._extract_vehicle_number(full_text),
        }

        fir_num = data.get('fir_number', '')
        year = data.get('year', '')
        if fir_num and year:
            data['fir_no'] = f"{fir_num}/{year}"

        court_name = self._extract_district(full_text)
        police_station = self._extract_police_station(full_text)
        
        if court_name:
            data['court_name'] = court_name
        if police_station:
            data['police_station_name'] = police_station

        return data

    def _extract_locations_with_ocr(self, html: str) -> Tuple[str, str]:
        """Extract district and police station using OCR on rendered content"""
        district = ""
        police_station = ""
        
        if not OCR_AVAILABLE:
            return district, police_station
            
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            
            options = Options()
            options.add_argument("--headless")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            
            driver = webdriver.Chrome(options=options)
            driver.get(f"about:blank")
            driver.execute_script(f"document.write(`{html}`);")
            
            element = driver.find_element("tag name", "body")
            location = element.location
            
            screenshot = driver.get_screenshot_as_png()
            img = Image.open(io.BytesIO(screenshot))
            
            ocr_text = pytesseract.image_to_string(img, lang='hin+eng', config='--psm 6 --oem 3')
            self.page1_ocr_text = normalize_extracted_value(ocr_text)
            
            district = self._extract_district_from_ocr(self.page1_ocr_text)
            police_station = self._extract_police_station_from_ocr(self.page1_ocr_text)
            
            driver.quit()
        except Exception as e:
            logger.warning(f"OCR extraction failed: {e}")
            
        return district, police_station

    def _extract_district_from_ocr(self, ocr_text: str) -> str:
        """Extract district from OCR text"""
        patterns = [
            r"जिला\s*[:\s]\s*([^\n]+)",
            r"District\s*[:\s]\s*([^\n]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, ocr_text, re.IGNORECASE)
            if match:
                value = self._minimal_clean(match.group(1))
                if value:
                    return normalize_extracted_value(value)
        return ""

    def _extract_police_station_from_ocr(self, ocr_text: str) -> str:
        """Extract police station from OCR text"""
        patterns = [
            r"थाना\s*[:\s]\s*([^\n]+)",
            r"P\.?S\.?\s*[:\s]\s*([^\n]+)",
            r"Police\s+Station\s*[:\s]\s*([^\n]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, ocr_text, re.IGNORECASE)
            if match:
                value = self._minimal_clean(match.group(1))
                if value:
                    return normalize_extracted_value(value)
        return ""

    def _get_text_content(self, soup: BeautifulSoup) -> str:
        """Extract clean text from HTML"""
        for script in soup(["script", "style"]):
            script.decompose()

        text = soup.get_text(separator='\n')
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        return '\n'.join(chunk for chunk in chunks if chunk)

    def _minimal_clean(self, value: str) -> str:
        """Remove only obvious separators and collapse whitespace. Preserve original text exactly."""
        if not value:
            return ""
        value = value.strip()
        # Remove trailing separators only
        value = re.sub(r'\s*:\s*$', '', value)
        value = re.sub(r'\s*\)\s*:\s*$', '', value)
        # Collapse whitespace and line breaks to single spaces
        value = ' '.join(value.split())
        return value

    def _extract_fir_number(self, text: str) -> str:
        """Extract FIR number"""
        patterns = [
            r"FIR\s*No\.?\s*\(\s*प्र\.?\s*सू\.?\s*रि\.?\s*सं\.?\s*\)\s*:\s*(\d+)",
            r"FIR\s*No\.?\s*:?\s*(\d+)",
            r"प्र\.?\s*सू\.?\s*रि\.?\s*सं\.?\s*:\s*(\d+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return ""

    def _extract_year(self, text: str) -> str:
        """Extract year"""
        patterns = [
            r"Year\s*\(\s*वर्ष\s*\)\s*:\s*(\d{4})",
            r"वर्ष\s*:\s*(\d{4})",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()

        year_match = re.search(r'(?:19|20)\d{2}', text)
        if year_match:
            return year_match.group(0)
        return ""

    def _extract_district(self, text: str) -> str:
        """Extract district name - raw extraction only, preserve original text"""
        patterns = [
            r"District\s*\(\s*जिला\s*\)\s*:\s*([^\n]+)",
            r"जिला\s*:\s*([^\n]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = self._minimal_clean(match.group(1))
                if value:
                    return value
        return ""

    def _extract_police_station(self, text: str) -> str:
        """Extract police station name - raw extraction only, preserve original text"""
        patterns = [
            r"P\.S\.\s*\(\s*थाना\s*\)\s*:\s*([^\n]+)",
            r"थाना\s*:\s*([^\n]+)",
            r"Police\s+Station\s*:\s*([^\n]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = self._minimal_clean(match.group(1))
                if value:
                    return value
        return ""

    def _extract_ipc_section(self, text: str) -> str:
        """Extract IPC/BNS sections"""
        sections = find_ipc_sections(text)
        return ", ".join(sections)

    def _extract_fir_date(self, text: str) -> str:
        """Extract FIR date"""
        patterns = [
            r"Date\s*and\s*Time\s*of\s*FIR\s*\(\s*प्र\.?\s*सू\.?\s*रि\.?\s*की\s*दिनांक\s*और\s*समय\s*\)\s*:\s*(\d{1,2}/\d{1,2}/\d{4})",
            r"दिनांक\s*:\s*(\d{1,2}/\d{1,2}/\d{4})",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()

        date_match = re.search(r'(\d{1,2}/\d{1,2}/\d{4})', text)
        if date_match:
            return date_match.group(1)
        return ""

    def _extract_accident_date(self, text: str) -> str:
        """Extract accident date"""
        patterns = [
            r"Date\s*from\s*\(\s*दिनांक\s*से\s*\)\s*:\s*(\d{1,2}/\d{1,2}/\d{4})",
            r"Date\s*To\s*\(\s*दिनांक\s*तक\)\s*:\s*(\d{1,2}/\d{1,2}/\d{4})",
            r"Date\s*To\s*\(.*?\)[:\s]*(\d{1,2}/\d{1,2}/\d{4})",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return ""

    def _extract_vehicle_number(self, text: str) -> str:
        """Extract vehicle number"""
        vehicles = find_all_vehicle_numbers(text)
        return vehicles[0] if vehicles else ""

    def _empty_data(self) -> Dict:
        """Return empty data structure"""
        return {
            'source_link': '',
            'fir_number': '',
            'year': '',
            'fir_no': '',
            'court_name': '',
            'police_station_name': '',
            'ipc_section': '',
            'fir_date': '',
            'accident_date': '',
            'vehicle_number': '',
        }


async def extract_firs_from_html(fir_html_list: List[Tuple[str, str]]) -> List[Tuple[Dict, str]]:
    """
    Extract FIR data from HTML content

    Args:
        fir_html_list: List of (html_content, source_url) tuples

    Returns:
        List of (data_dict, source_url) tuples
    """
    extractor = HTMLFIRDataExtractor()
    results = []

    for html, source_url in fir_html_list:
        data = extractor._parse_html_content(html, source_url)
        results.append((data, source_url))

    return results