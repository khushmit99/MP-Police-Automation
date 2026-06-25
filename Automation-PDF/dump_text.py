import sys
import re
from pathlib import Path

sys.path.append(r"c:\Users\Dell\Documents\GitHub\Automation-PDF")
from extractor import FIRDataExtractor

pdf_files = list(Path(r"c:\Users\Dell\Documents\GitHub\Automation-PDF\temp_pdfs").glob("*.pdf"))
if not pdf_files:
    print("No PDFs found!")
    sys.exit(1)

pdf_path = str(pdf_files[0])
print(f"Using PDF: {pdf_path}")

extractor = FIRDataExtractor()
extractor.extract_from_pdf(pdf_path)

with open("full_text_dump.txt", "w", encoding="utf-8") as f:
    f.write(extractor.full_text or "")
