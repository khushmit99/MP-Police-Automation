import sys
sys.path.append(r"c:\Users\Dell\Documents\GitHub\Automation-PDF")
from extractor import FIRDataExtractor
extractor = FIRDataExtractor()

# Test string
text = "जिला: आगर मालवा _.5. ( थाना: आगर"
court, ps = extractor._extract_court_ps_from_raw_ocr(text)

from patterns import clean_extracted_text
print("Court:")
print(repr(court))
print(repr(clean_extracted_text(court)))

print("PS:")
print(repr(ps))
print(repr(clean_extracted_text(ps)))
