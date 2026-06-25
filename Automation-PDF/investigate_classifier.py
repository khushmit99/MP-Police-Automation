"""
Diagnostic script - Investigation of PDF_TYPE classifier accuracy.
Does NOT modify any production code.
Focus: Why are heavily garbled PDFs being classified as NORMAL?
"""

import sys
from pathlib import Path
import csv

import pdfplumber  # Reliable in this environment (used in pdfplumber stage)

pdfs = [
    "temp_pdfs/FIR_20260524_185016_IIF1.pdf",
    "temp_pdfs/FIR_20260524_184901_IIF1.pdf",
    "temp_pdfs/FIR_20260524_184457_IIF1.pdf",
    "temp_pdfs/FIR_20260524_184343_IIF1.pdf",
    "temp_pdfs/FIR_20260524_183428_IIF1.pdf",
    "temp_pdfs/FIR_20260524_180427_IIF1.pdf",
    "temp_pdfs/FIR_20260524_180311_IIF1.pdf",
    "temp_pdfs/FIR_20260524_180156_IIF1.pdf",
    "temp_pdfs/FIR_20260524_175955_IIF1.pdf",
    "temp_pdfs/FIR_20260524_175840_IIF1.pdf",
]

THRESHOLD = 8  # current threshold in _classify_pdf_type

rows = []
print("=" * 100)
print("PDF CLASSIFIER INVESTIGATION - SAME 10 PDFs")
print("=" * 100)

for pdf_path in pdfs:
    name = Path(pdf_path).name
    try:
        with pdfplumber.open(pdf_path) as pdf:
            # Raw text from first page
            page0_text = pdf.pages[0].extract_text() or "" if len(pdf.pages) > 0 else ""
            
            # Raw text from second page
            page1_text = pdf.pages[1].extract_text() or "" if len(pdf.pages) > 1 else ""
            
            # Combined probe text (what classifier would see from first 2 pages)
            probe_text = page0_text + "\n" + page1_text
            
            # Full document text
            full_text = ""
            for page in pdf.pages:
                full_text += (page.extract_text() or "") + "\n"
        
        cid_in_page0 = page0_text.count("(cid:")
        cid_in_page1 = page1_text.count("(cid:")
        cid_in_probe = probe_text.count("(cid:")
        cid_in_full = full_text.count("(cid:")
        
        # What the classifier would decide
        classification = "CORRUPTED_TEXT_LAYER" if cid_in_probe > THRESHOLD else "NORMAL"
        
        row = {
            "PDF": name,
            "CID_COUNT_probe": cid_in_probe,
            "CID_COUNT_page0": cid_in_page0,
            "CID_COUNT_page1": cid_in_page1,
            "CID_COUNT_full": cid_in_full,
            "TEXT_LENGTH_probe": len(probe_text),
            "TEXT_LENGTH_full": len(full_text),
            "PDF_TYPE": classification
        }
        rows.append(row)
        
        print(f"\nPDF Name: {name}")
        print(f"  (cid:) count in probe (first 2 pages): {cid_in_probe}")
        print(f"  (cid:) count in page 0 only:           {cid_in_page0}")
        print(f"  (cid:) count in page 1 only:           {cid_in_page1}")
        print(f"  (cid:) count in full document:         {cid_in_full}")
        print(f"  Probe text length:                     {len(probe_text)}")
        print(f"  Full text length:                      {len(full_text)}")
        print(f"  Classification result:                 {classification}")
        
        # Show sample from page 0 if it has (cid:)
        if cid_in_page0 > 0:
            # Find a snippet containing (cid:
            idx = page0_text.find("(cid:")
            if idx != -1:
                start = max(0, idx - 40)
                end = min(len(page0_text), idx + 80)
                snippet = page0_text[start:end].replace('\n', ' ')
                print(f"  RAW TEXT SNIPPET (page 0, around (cid:): ...{snippet}...")
        
    except Exception as e:
        print(f"\nPDF Name: {name}")
        print(f"  ERROR: {e}")
        rows.append({
            "PDF": name,
            "CID_COUNT_probe": -1,
            "CID_COUNT_page0": -1,
            "CID_COUNT_page1": -1,
            "CID_COUNT_full": -1,
            "TEXT_LENGTH_probe": 0,
            "TEXT_LENGTH_full": 0,
            "PDF_TYPE": "ERROR"
        })

# Save CSV
csv_path = "classification_report.csv"
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=[
        "PDF", "CID_COUNT_probe", "CID_COUNT_page0", "CID_COUNT_page1", 
        "CID_COUNT_full", "TEXT_LENGTH_probe", "TEXT_LENGTH_full", "PDF_TYPE"
    ])
    writer.writeheader()
    writer.writerows(rows)

print("\n" + "=" * 100)
print(f"classification_report.csv saved with {len(rows)} rows")
print("=" * 100)

# Summary
normal_count = sum(1 for r in rows if r["PDF_TYPE"] == "NORMAL")
corrupted_count = sum(1 for r in rows if r["PDF_TYPE"] == "CORRUPTED_TEXT_LAYER")
print(f"\nSummary:")
print(f"  Classified as NORMAL:               {normal_count}/10")
print(f"  Classified as CORRUPTED_TEXT_LAYER: {corrupted_count}/10")
print(f"  Current threshold: > {THRESHOLD} occurrences of '(cid:' in first 2 pages")
