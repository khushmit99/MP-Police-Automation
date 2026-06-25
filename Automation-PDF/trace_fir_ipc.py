"""
TRACE FIR No. and IPC extraction with detailed debugging output

This script:
1. Extracts raw PDF text around FIR label
2. Shows all FIR candidates and explains selection
3. Extracts raw PDF text around IPC/BNS context
4. Shows all IPC candidates and explains selection
5. Prints final result before Excel write
"""

import re
import sys
from pathlib import Path
from typing import List, Tuple, Optional

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from extractor import (
    FIRDataExtractor, normalize_digits, clean_fir_number, clean_year
)
from patterns import (
    FIR_NO_STRATEGIES, IPC_STRATEGIES, FIR_DATE_STRATEGIES, ACCIDENT_DATE_STRATEGIES,
    find_ipc_sections, normalize_ipc_section, extract_with_pattern,
    extract_multiple_patterns
)

# Use the downloaded PDF
PDF_PATH = "temp_pdfs/FIR_20260527_194431_IIF1.pdf"


def print_section(title: str):
    """Print a formatted section header"""
    print("\n" + "="*80)
    print(f" {title}")
    print("="*80)


def extract_raw_pdf_text(pdf_path: str) -> str:
    """Extract raw text from PDF"""
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            text = ""
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
            return text
    except Exception as e:
        print(f"ERROR extracting PDF: {e}")
        return ""


def find_context_around_label(text: str, label_pattern: str, context_chars: int = 200) -> List[str]:
    """Find all occurrences of a label and return surrounding context"""
    contexts = []
    normalized = normalize_digits(text)
    
    for match in re.finditer(label_pattern, normalized, re.IGNORECASE):
        start = max(0, match.start() - context_chars // 2)
        end = min(len(normalized), match.end() + context_chars // 2)
        context = normalized[start:end]
        contexts.append(context)
    
    return contexts


def trace_fir_no_extraction(raw_text: str):
    """Trace FIR No extraction with detailed candidate analysis"""
    print_section("STEP 1: FIR No. EXTRACTION TRACE")
    
    normalized = normalize_digits(raw_text)
    
    # Show context around FIR label
    print("\n[1a] RAW PDF TEXT AROUND 'FIR No.' LABEL:")
    print("-" * 80)
    
    fir_contexts = find_context_around_label(normalized, r"FIR\s*No\.?", context_chars=300)
    
    if fir_contexts:
        for i, context in enumerate(fir_contexts, 1):
            # Clean up for display
            display_context = re.sub(r'\s+', ' ', context).strip()
            print(f"\nContext {i}:")
            print(f"  {display_context[:300]}...")
    else:
        print("  (No FIR No. label found)")
    
    # Try all FIR strategies
    print("\n[1b] FIR CANDIDATES FROM ALL STRATEGIES:")
    print("-" * 80)
    
    candidates = []
    
    for strategy_idx, pattern in enumerate(FIR_NO_STRATEGIES, 1):
        match = re.search(pattern, normalized, re.IGNORECASE | re.MULTILINE)
        if match:
            raw_value = match.group(1)
            cleaned = clean_fir_number(raw_value, allow_short=True)
            candidates.append({
                'strategy': f"Strategy {strategy_idx}",
                'pattern': pattern[:60],
                'raw_value': raw_value,
                'cleaned_value': cleaned,
                'confidence': 100 - (strategy_idx - 1) * 5
            })
            print(f"\nCandidate {strategy_idx}:")
            print(f"  Strategy: {strategy_idx}")
            print(f"  Pattern: {pattern[:80]}")
            print(f"  Raw Value: {raw_value!r}")
            print(f"  Cleaned: {cleaned!r}")
            print(f"  Confidence: {100 - (strategy_idx - 1) * 5}")
    
    # Check for XXXX/YYYY format candidates (preferred format)
    print("\n[1c] CHECKING FOR PREFERRED FORMAT (XXXX/YYYY):")
    print("-" * 80)
    
    slash_pattern = r"(?<![/-])\b([0-9]{3,8})\s*/\s*(?:19|20)\d{2}\b"
    slash_matches = list(re.finditer(slash_pattern, normalized))
    
    if slash_matches:
        for match in slash_matches:
            fir_num = match.group(1)
            print(f"\nFound FIR/Year pattern: {match.group(0)!r}")
            print(f"  FIR Number part: {fir_num!r}")
            print(f"  Context: ...{normalized[max(0, match.start()-50):match.end()+50]}...")
    else:
        print("  (No XXXX/YYYY format found)")
    
    # Final selection
    print("\n[1d] FINAL FIR No. SELECTION:")
    print("-" * 80)
    
    if candidates:
        chosen = candidates[0]
        print(f"\nChosen: {chosen['cleaned_value']!r}")
        print(f"  From: {chosen['strategy']}")
        print(f"  Raw: {chosen['raw_value']!r}")
        print(f"  Reason: Strategy {chosen['strategy'].split()[-1]} matched first with pattern")
        if chosen['cleaned_value']:
            if '/' not in str(chosen['cleaned_value']):
                print(f"  WARNING: Does not match XXXX/YYYY format (isolated number: {chosen['cleaned_value']!r})")
        return chosen['cleaned_value']
    else:
        print("\nNone: No valid FIR number found")
        return None


def trace_ipc_extraction(raw_text: str):
    """Trace IPC/BNS extraction with detailed analysis"""
    print_section("STEP 2: IPC UNDER SECTION EXTRACTION TRACE")
    
    normalized = normalize_digits(raw_text)
    
    # Show context around IPC/BNS related labels
    print("\n[2a] RAW PDF TEXT AROUND IPC/BNS LABELS:")
    print("-" * 80)
    
    labels = [
        (r"(?i)\bIPC\b", "IPC"),
        (r"(?i)\bBNS\b", "BNS"),
        (r"(?i)Sections?", "Sections"),
        (r"(?i)Acts?", "Acts"),
    ]
    
    all_contexts = {}
    for pattern, label_name in labels:
        contexts = find_context_around_label(normalized, pattern, context_chars=300)
        if contexts:
            all_contexts[label_name] = contexts
            for i, context in enumerate(contexts, 1):
                display_context = re.sub(r'\s+', ' ', context).strip()
                print(f"\n{label_name} Context {i}:")
                print(f"  {display_context[:300]}...")
    
    if not all_contexts:
        print("  (No IPC/BNS/Sections/Acts labels found)")
    
    # Try all IPC strategies
    print("\n[2b] IPC CANDIDATES FROM ALL STRATEGIES:")
    print("-" * 80)
    
    candidates = []
    
    for strategy_idx, pattern in enumerate(IPC_STRATEGIES, 1):
        match = re.search(pattern, normalized, re.IGNORECASE | re.MULTILINE)
        if match:
            raw_value = match.group(1)
            candidates.append({
                'strategy': f"Strategy {strategy_idx}",
                'pattern': pattern[:60],
                'raw_value': raw_value,
                'confidence': 100 - (strategy_idx - 1) * 5
            })
            print(f"\nCandidate {strategy_idx}:")
            print(f"  Strategy: {strategy_idx}")
            print(f"  Pattern: {pattern[:80]}")
            print(f"  Raw Value: {raw_value!r}")
            print(f"  Confidence: {100 - (strategy_idx - 1) * 5}")
    
    # Find all section numbers using find_ipc_sections
    print("\n[2c] CANONICAL SECTIONS FOUND:")
    print("-" * 80)
    
    canonical_sections = find_ipc_sections(normalized)
    print(f"\nCanonical sections: {canonical_sections}")
    
    # Check for preferred format
    print("\n[2d] CHECKING PREFERRED SECTION FORMATS:")
    print("-" * 80)
    
    preferred_formats = [
        (r"106\s*(?:\(?\s*1\s*\)?|[/\-]\s*1)", "106(1) - Death"),
        (r"125\s*\(?\s*a\s*\)?", "125(a) - Injuries/Fracture"),
        (r"\b281\b", "281 - Rash Driving"),
        (r"324\b", "324 - Property Damage"),
    ]
    
    for pattern, description in preferred_formats:
        match = re.search(pattern, normalized, re.IGNORECASE)
        if match:
            print(f"\n✓ Found: {description}")
            print(f"  Match: {match.group(0)!r}")
            print(f"  Context: ...{normalized[max(0, match.start()-50):match.end()+50]}...")
        else:
            print(f"\n✗ Not found: {description}")
    
    # Final selection
    print("\n[2e] FINAL IPC SELECTION:")
    print("-" * 80)
    
    if canonical_sections:
        chosen = canonical_sections[0]
        print(f"\nChosen: {chosen!r}")
        print(f"  Type: Canonical section")
        print(f"  All found sections: {canonical_sections}")
        print(f"  Reason: First canonical section from find_ipc_sections()")
        return chosen
    elif candidates:
        chosen = candidates[0]
        print(f"\nChosen: {chosen['raw_value']!r}")
        print(f"  From: {chosen['strategy']}")
        print(f"  Reason: Strategy {chosen['strategy'].split()[-1]} matched first")
        return chosen['raw_value']
    else:
        print("\nNone: No valid IPC section found")
        return None


def main():
    """Main trace function"""
    print("\n" + "="*80)
    print(" FIR No. and IPC EXTRACTION TRACE")
    print("="*80)
    print(f"\nPDF: {PDF_PATH}")
    
    # Check if PDF exists
    if not Path(PDF_PATH).exists():
        print(f"\nERROR: PDF not found at {PDF_PATH}")
        print("\nAvailable PDFs:")
        for pdf in Path("temp_pdfs").glob("*.pdf"):
            print(f"  - {pdf}")
        return
    
    # Extract raw PDF text
    print("\n[Step 0] Extracting raw PDF text...")
    raw_text = extract_raw_pdf_text(PDF_PATH)
    
    if not raw_text:
        print("ERROR: Could not extract text from PDF")
        return
    
    print(f"  ✓ Extracted {len(raw_text)} characters from PDF")
    
    # Trace FIR No extraction
    fir_no = trace_fir_no_extraction(raw_text)
    
    # Trace IPC extraction
    ipc = trace_ipc_extraction(raw_text)
    
    # Run actual extractor for comparison
    print_section("STEP 3: ACTUAL EXTRACTOR RESULTS")
    print("\nRunning FIRDataExtractor on the same PDF...")
    
    extractor = FIRDataExtractor()
    data = extractor.extract_from_pdf(PDF_PATH)
    
    print("\nExtracted Data:")
    for key in ['fir_no', 'ipc_section', 'fir_date', 'accident_date', 'vehicle_number', 'court_name', 'police_station_name']:
        print(f"  {key}: {data.get(key)!r}")
    
    # Final comparison
    print_section("FINAL RESULT COMPARISON")
    
    print(f"\nTrace Analysis:")
    print(f"  FIR No: {fir_no!r}")
    print(f"  IPC: {ipc!r}")
    
    print(f"\nActual Extraction:")
    print(f"  FIR No: {data.get('fir_no')!r}")
    print(f"  IPC: {data.get('ipc_section')!r}")
    
    print(f"\nMatch:")
    print(f"  FIR No: {'✓ MATCH' if fir_no == data.get('fir_no') else '✗ MISMATCH'}")
    print(f"  IPC: {'✓ MATCH' if ipc == data.get('ipc_section') else '✗ MISMATCH'}")


if __name__ == "__main__":
    main()
