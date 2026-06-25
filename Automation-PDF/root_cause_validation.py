import sys
import re
from pathlib import Path

# Add project root to path
sys.path.append(r"c:\Users\Dell\Documents\GitHub\Automation-PDF")

from extractor import FIRDataExtractor
import pdfplumber

pdf_files = list(Path(r"c:\Users\Dell\Documents\GitHub\Automation-PDF\temp_pdfs").glob("*.pdf"))[:5]

if not pdf_files:
    print("No PDFs found!")
    sys.exit(1)

FIRDataExtractor.reset_counters()

for pdf_path in pdf_files:
    print(f"\n=============================================")
    print(f"VALIDATING PDF: {pdf_path.name}")
    print(f"=============================================")
    
    # Run full extraction to populate `self.full_text` and `self.extracted_data`
    extractor = FIRDataExtractor()
    extractor.extract_from_pdf(str(pdf_path))
    
    source = extractor.full_text
    if not source:
        print("NO TEXT LAYER FOUND.")
        continue

    # --- Point 6 ---
    pt6_match = re.search(
        r"6\.\s*(?:Complainant\s*/\s*Informant|शिकायतकर्ता\s*/\s*(?:फरियादी|सूचनाकर्ता|परिवादी))"
        r"(.*?)(?=\n\s*7\.|\Z)",
        re.sub(r"\(cid:\d+\)", "", source),
        re.IGNORECASE | re.DOTALL,
    )
    print(f"POINT6_BLOCK_FOUND: {'YES' if pt6_match else 'NO'}")
    if pt6_match:
        print(f"POINT6_RAW_BLOCK:\n{repr(pt6_match.group(1)[:1000])}")
        
    # --- Point 12 ---
    pt12_match = re.search(
        r"12\.\s*(?:First\s+Information\s+[Cc]ontents?|प्रथम\s+सूचना\s+(?:की\s+)?(?:विषय-?वस्तु|विवरण))"
        r"\s*(?:\([^)]*\))?\s*[:\-]?\s*\n?"
        r"(.*?)(?=\n\s*13\.|\Z)",
        source,
        re.IGNORECASE | re.DOTALL,
    )
    print(f"POINT12_MATCH_FOUND: {'YES' if pt12_match else 'NO'}")
    if pt12_match:
        raw_pt12 = pt12_match.group(1).strip()
        clean_pt12 = re.sub(r"\(cid:\d+\)", "", raw_pt12)
        print(f"POINT12_RAW_LENGTH: {len(raw_pt12)}")
        print(f"POINT12_CLEAN_LENGTH: {len(clean_pt12)}")
        # Check if extractor blanks it
        is_blanked = "(cid:" in raw_pt12
        print(f"POINT12_SOURCE (Extractor outcome): {'BLANKED DUE TO CID' if is_blanked else 'RETAINED'}")

    # --- IO Block ---
    io_match = re.search(
        r"(?:Action\s+taken.*?Item\s+No\.\s*2|Item\s+No\.\s*2(?:[^A-Za-z0-9]*)?(?:\n|$))"
        r".*?\n\s*(?:\(2\)|2\.)\s*(.*?)(?=\n\s*(?:\(3\)|3\.)|\n\s*(?:\(4\)|4\.)|\Z)",
        source,
        re.IGNORECASE | re.DOTALL,
    )
    if not io_match:
        # Fallback
        io_match = re.search(
            r"13\.\s*Action\s+taken(.*?)(?=\n\s*14\.|\Z)",
            source,
            re.IGNORECASE | re.DOTALL,
        )

    print(f"IO_BLOCK_FOUND: {'YES' if io_match else 'NO'}")
    if io_match:
        io_raw = io_match.group(1).strip()
        print(f"IO_BLOCK_RAW:\n{repr(io_raw)}")
        print(f"IO_BLOCK_CLEAN:\n{repr(re.sub(r'\(cid:\d+\)', '', io_raw))}")
        
        # IO Rank and Badge regexes
        # Print the exact text surrounding Rank and No. labels
        rank_idx = io_raw.find("Rank")
        if rank_idx != -1:
            start = max(0, rank_idx - 100)
            end = min(len(io_raw), rank_idx + 100)
            print(f"SURROUNDING RANK:\n{repr(io_raw[start:end])}")
            
        no_idx = io_raw.find("No.")
        if no_idx != -1:
            start = max(0, no_idx - 100)
            end = min(len(io_raw), no_idx + 100)
            print(f"SURROUNDING No.:\n{repr(io_raw[start:end])}")

    # --- District ---
    # We want to see how district is extracted in PyMuPDF/pdfplumber stage.
    # District is usually printed from `self.extracted_data.get('district')`
    print(f"DISTRICT_CLEAN (from extracted_data): {repr(extractor.extracted_data.get('district', ''))}")
    # Let's search raw text for the District block
    dist_match = re.search(r"District\s*(?:\([^)]*\))?\s*[:\-]?\s*([^\n\r]+)", source, re.IGNORECASE)
    if dist_match:
        print(f"DISTRICT_RAW (from text): {repr(dist_match.group(1))}")

# ── Print coverage summary across all 5 PDFs ────────────────────────────────
FIRDataExtractor.print_coverage_report()
