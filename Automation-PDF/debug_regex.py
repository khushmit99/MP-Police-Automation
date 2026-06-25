import sys
import re
from pathlib import Path

# Add project root to path
sys.path.append(r"c:\Users\Dell\Documents\GitHub\Automation-PDF")

from extractor import FIRDataExtractor

pdf_path = r"c:\Users\Dell\Documents\GitHub\Automation-PDF\temp_pdfs\FIR_20260615_165322_IIF1.pdf"
extractor = FIRDataExtractor()
data = extractor.extract_from_pdf(pdf_path)

# Print debug info required by user
full_text = extractor.full_text or ""
ocr_text = extractor.page1_ocr_text or ""

print(f"Full Text Length: {len(full_text)}")
print(f"OCR Text Length: {len(ocr_text)}")

print("\n--- DEBUGGING NEW FIELDS ---")

def show_context(text, start, end, padding=200):
    s = max(0, start - padding)
    e = min(len(text), end + padding)
    print(f"\n--- Context ({start}-{end}) ---")
    print(text[s:e])
    print("-" * 30)

# Replicate the point 6 match
pt6_match = re.search(
    r"6\.\s*(?:Complainant\s*/\s*Informant|शिकायतकर्ता\s*/\s*(?:फरियादी|सूचनाकर्ता|परिवादी))"
    r"(.*?)(?=\n\s*7\.|\Z)",
    full_text,
    re.IGNORECASE | re.DOTALL,
)

print("\nFIELD_NAME: Point 6 Block")
if pt6_match:
    print("MATCH FOUND: YES")
    print("SOURCE: TEXT_LAYER")
    print(f"CAPTURED VALUE: {repr(pt6_match.group(1)[:100])}...")
    show_context(full_text, pt6_match.start(0), pt6_match.end(0))
    pt6_block = pt6_match.group(1)
    
    # Complainant Name
    name_match = re.search(
        r"Name\s*(?:\([^)]*\))?\s*[:\-]?\s*([A-Za-z\u0900-\u097f][^\n\r]{1,80})",
        pt6_block,
        re.IGNORECASE,
    )
    print("\nFIELD_NAME: Complainant Name")
    if name_match:
        print("MATCH FOUND: YES")
        print("CAPTURED VALUE:", repr(name_match.group(1)))
    else:
        print("MATCH FOUND: NO")
        print("REGEX USED: r\"Name\\s*(?:\\([^)]*\\))?\\s*[:\\-]?\\s*([A-Za-z\\u0900-\\u097f][^\\n\\r]{1,80})\"")

    # Mobile
    mobile_match = re.search(
        r"(?:Mobile(?:\s*No\.?)?|मोबाइल(?:\s*नं\.?)?)\s*[:\-]?\s*([6-9]\d{9}|\d{10,11})",
        pt6_block,
        re.IGNORECASE,
    )
    print("\nFIELD_NAME: Complainant Mobile")
    if mobile_match:
        print("MATCH FOUND: YES")
        print("CAPTURED VALUE:", repr(mobile_match.group(1)))
    else:
        print("MATCH FOUND: NO")

else:
    print("MATCH FOUND: NO")
    print("REGEX USED: r\"6\\.\\s*(?:Complainant\\s*/\\s*Informant|शिकायतकर्ता\\s*/\\s*(?:फरियादी|सूचनाकर्ता|परिवादी)).*?(?=\\n\\s*7\\.|\\Z)\"")
    print("\nLooking for '6.' manually:")
    for match in re.finditer(r".{0,20}6\..{0,50}", full_text):
        print(repr(match.group(0)))


# 12. First Information Contents
pt12_match = re.search(
    r"12\.\s*(?:First\s+Information\s+[Cc]ontents?|प्रथम\s+सूचना\s+(?:की\s+)?(?:विषय-?वस्तु|विवरण))"
    r"\s*(?:\([^)]*\))?\s*[:\-]?\s*\n?"
    r"(.*?)(?=\n\s*13\.|\Z)",
    full_text,
    re.IGNORECASE | re.DOTALL,
)

print("\nFIELD_NAME: First Information Contents")
if pt12_match:
    print("MATCH FOUND: YES")
    print("SOURCE: TEXT_LAYER")
    print(f"CAPTURED VALUE: {repr(pt12_match.group(1)[:100])}...")
    show_context(full_text, pt12_match.start(0), pt12_match.end(0))
else:
    print("MATCH FOUND: NO")
    print("REGEX USED: r\"12\\.\\s*(?:First\\s+Information\\s+[Cc]ontents?|प्रथम\\s+सूचना\\s+(?:की\\s+)?(?:विषय-?वस्तु|विवरण))\"")
    print("\nLooking for '12.' manually:")
    for match in re.finditer(r".{0,20}12\..{0,50}", full_text):
        print("Manual search:", repr(match.group(0)))

# 13. Action Taken / IO
pt13_match = re.search(
    r"13\.\s*Action\s+taken.*?(?=\n\s*14\.|\Z)",
    full_text,
    re.IGNORECASE | re.DOTALL,
)
print("\nFIELD_NAME: Point 13 Block")
if pt13_match:
    print("MATCH FOUND: YES")
    print("SOURCE: TEXT_LAYER")
    show_context(full_text, pt13_match.start(0), pt13_match.end(0))
    pt13_block = pt13_match.group(0)
    
    io_block_match = re.search(
        r"\(2\)\s*\n?Directed\s*\(Name\s+of\s+I\.O\.\)"
        r"(.*?)(?=\(3\)|\(4\)|\Z)",
        pt13_block,
        re.IGNORECASE | re.DOTALL,
    )
    print("\nFIELD_NAME: IO Block (2)")
    if io_block_match:
        print("MATCH FOUND: YES")
        io_block = io_block_match.group(1)
        print("CAPTURED VALUE:", repr(io_block))
        
        io_name_match = re.search(
            r"(?:Rank\s*(?:\([^)]*\))?\s*[:\-]?)?\s*\n\s*([A-Z][A-Z ]{2,})\s*\n",
            io_block,
        )
        print("\nFIELD_NAME: IO Name")
        if io_name_match:
            print("MATCH FOUND: YES")
            print("CAPTURED VALUE:", repr(io_name_match.group(1)))
        else:
            print("MATCH FOUND: NO")
            print("Looking for IO Name manually in block:", repr(io_block))
    else:
        print("MATCH FOUND: NO")
        print("REGEX USED: r\"\\(2\\)\\s*\\n?Directed\\s*\\(Name\\s+of\\s+I\\.O\\.\\)\"")
        print("\nLooking for '(2)' manually in pt 13:")
        for match in re.finditer(r".{0,20}\(2\).{0,50}", pt13_block):
            print("Manual search:", repr(match.group(0)))

else:
    print("MATCH FOUND: NO")
    for match in re.finditer(r".{0,20}13\..{0,50}", full_text):
        print("Manual search:", repr(match.group(0)))

