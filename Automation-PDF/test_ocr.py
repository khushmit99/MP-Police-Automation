import sys
from pathlib import Path
sys.path.append(r"c:\Users\Dell\Documents\GitHub\Automation-PDF")
from extractor import FIRDataExtractor
from PIL import Image

pdf_path = r"C:\Users\Dell\Documents\GitHub\Automation-PDF\temp_pdfs\FIR_20260624_134913_IIF1.pdf"
extractor = FIRDataExtractor()

img = extractor._render_page1_image(pdf_path)
ocr_text = extractor._run_tesseract_ocr(img)
print("--- OCR TEXT ---")
print(repr(ocr_text))

court, ps = extractor._extract_court_ps_from_raw_ocr(ocr_text)
print("--- RAW MATCHES ---")
print("Court:", repr(court))
print("PS:", repr(ps))
