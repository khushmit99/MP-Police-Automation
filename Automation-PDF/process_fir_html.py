"""
Process FIR HTML content and export to Excel
Usage: python process_fir_html.py [HTML_FILE]
"""
import sys
from pathlib import Path
from html_scraper import HTMLFIRDataExtractor
from excel_writer import create_fir_excel_report
from config import EXCEL_OUTPUT_FILE


def main():
    if len(sys.argv) < 2:
        print("Usage: python process_fir_html.py <html_file_or_url>")
        print("\nPass HTML file content or use the webfetch tool first")
        return
    
    input_source = sys.argv[1]
    
    # Check if it's a file
    if Path(input_source).exists():
        html_content = Path(input_source).read_text(encoding='utf-8')
        source_url = f"file://{input_source}"
    else:
        # Assume it's a URL - for now requires pre-fetched HTML
        print("Error: Please provide an HTML file or use webfetch to get HTML first")
        return
    
    # Extract data
    extractor = HTMLFIRDataExtractor()
    data = extractor._parse_html_content(html_content, source_url)
    
    print(f"Extracted FIR data:")
    print(f"  FIR No: {data['fir_no']}")
    print(f"  District: {data['court_name']}")
    print(f"  Police Station: {data['police_station_name']}")
    print(f"  IPC Section: {data['ipc_section']}")
    print(f"  FIR Date: {data['fir_date']}")
    
    # Create Excel
    success = create_fir_excel_report([data], [source_url], EXCEL_OUTPUT_FILE)
    if success:
        print(f"\nExcel report created: {EXCEL_OUTPUT_FILE}")
    else:
        print("\nFailed to create Excel report")


if __name__ == "__main__":
    main()