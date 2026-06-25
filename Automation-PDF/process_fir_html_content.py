"""
Process FIR HTML content directly (from webfetch) and export to Excel
This bypasses SSL issues by accepting HTML content directly
"""
import sys
from pathlib import Path
from html_scraper import HTMLFIRDataExtractor
from excel_writer import create_fir_excel_report
from config import EXCEL_OUTPUT_FILE


def process_fir_html(html_content: str, source_url: str) -> bool:
    """
    Process FIR HTML content and create Excel report
    
    Args:
        html_content: Raw HTML from webfetch
        source_url: Source URL for reference in Excel
        
    Returns:
        True if successful
    """
    extractor = HTMLFIRDataExtractor()
    data = extractor._parse_html_content(html_content, source_url)
    
    def _safe(v):
        return str(v or "").encode("ascii", "replace").decode()
    print("Court Name:", _safe(data.get('court_name', '')))
    print("Police Station Name:", _safe(data.get('police_station_name', '')))
    print("FIR No:", _safe(data.get('fir_no', '')))
    print("Vehicle Number:", _safe(data.get('vehicle_number', '')))
    print("IPC:", _safe(data.get('ipc_section', '')))
    print("FIR Date:", _safe(data.get('fir_date', '')))
    print("Accident Date:", _safe(data.get('accident_date', '')))
    print("District:", _safe(data.get('court_name', '')))
    
    success = create_fir_excel_report([data], [source_url], EXCEL_OUTPUT_FILE)
    if success:
        print(f"\nExcel report created: {EXCEL_OUTPUT_FILE}")
    else:
        print("\nFailed to create Excel report")
    
    return success


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python process_fir_html_content.py <html_file>")
        print("\nExample:")
        print("  1. Use webfetch to get HTML content")
        print("  2. Save to a file")
        print("  3. Run: python process_fir_html_content.py fir_content.html")
        sys.exit(1)
    
    html_file = Path(sys.argv[1])
    if not html_file.exists():
        print(f"Error: File not found: {html_file}")
        sys.exit(1)
    
    html_content = html_file.read_text(encoding='utf-8')
    source_url = f"file:///{html_file.resolve()}"
    
    process_fir_html(html_content, source_url)