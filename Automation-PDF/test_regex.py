import sys
from pathlib import Path

# Add project root to path
sys.path.append(r"c:\Users\Dell\Documents\GitHub\Automation-PDF")

from extractor import FIRDataExtractor

with open("full_pdf_text.txt", "r", encoding="utf-8") as f:
    full_text = f.read()

# Since full_pdf_text contains multiple PDFs, split them by ==========
texts = full_text.split("==========")
pdf_texts = [t.strip() for t in texts if "FIR_" in t]

# Just run the extractor on the raw text
extractor = FIRDataExtractor()
extractor.full_text = full_text
extractor.source_pdf_path = "mock.pdf"
extractor._extract_label_based_fields()
extractor._extract_new_fields(full_text)
