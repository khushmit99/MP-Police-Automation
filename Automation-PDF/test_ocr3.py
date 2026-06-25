import sys
sys.path.append(r"c:\Users\Dell\Documents\GitHub\Automation-PDF")
from extractor import FIRDataExtractor
import codecs

pdf_path = r"C:\Users\Dell\Documents\GitHub\Automation-PDF\temp_pdfs\FIR_20260624_134913_IIF1.pdf"
extractor = FIRDataExtractor()

img = extractor._render_page1_image(pdf_path)
ocr_text = extractor._run_tesseract_ocr(img)

with codecs.open("ocr_output.txt", "w", "utf-8") as f:
    f.write(ocr_text)

court, ps = extractor._extract_court_ps_from_raw_ocr(ocr_text)
with codecs.open("ocr_matches.txt", "w", "utf-8") as f:
    f.write(f"Court: {court}\nPS: {ps}")
