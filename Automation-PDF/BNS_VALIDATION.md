# BNS Section Validation System

## Overview

The FIR Processing System now uses **BNS Section Validation** to filter and process only relevant FIRs. Only FIRs containing specific BNS (Bharatiya Nyaya Sanhita) sections are processed and included in the final Excel report.

---

## Target BNS Sections

The system accepts FIRs containing ANY of these target sections:

### 1. **281 BNS** - Rash Driving

- Applies to cases involving rash or negligent driving
- Often related to traffic accidents

### 2. **125(a) BNS** - Injuries

- Applies to cases involving causing hurt/injuries
- Also used for fracture cases

### 3. **106(1) BNS** - Death

- Applies to cases involving death of persons
- Most serious category

### 4. **324 BNS** - Property Damage

- Applies to cases involving damage to property
- Environmental or structural damage cases

---

## Validation Logic

### Acceptance Criteria

```
IF FIR contains ANY of (281, 125(a), 106(1), 324):
    ✓ ACCEPT - Process and include in report
ELSE:
    ✗ REJECT - Skip entirely
```

### Supported Formats

The system recognizes various formats and notations:

```
Accepted Formats:
✓ 281
✓ 281 BNS
✓ 281 IPC

✓ 125(a)
✓ 125 (a)
✓ 125a
✓ 125(a) BNS
✓ 125(a) IPC

✓ 106(1)
✓ 106 (1)
✓ 106 1
✓ 106(1) BNS
✓ 106(1) IPC

✓ 324
✓ 324 BNS
✓ 324 IPC
```

---

## Configuration

### Setting Validation Mode

Edit `config.py` to choose validation mode:

```python
# Use BNS section validation (recommended)
VALIDATION_MODE = "bns"

# Or use legacy keyword validation
# VALIDATION_MODE = "keywords"
```

### Target Sections

Customize target sections in `config.py`:

```python
TARGET_BNS_SECTIONS = [
    "281",      # Rash Driving
    "125(a)",   # Injuries / Fracture
    "106(1)",   # Death
    "324",      # Property Damage
]
```

### Regex Patterns

Patterns are defined in `patterns.py`:

```python
BNS_281_PATTERN = r"281\s*(?:BNS|IPC)?"
BNS_125A_PATTERN = r"125\s*\(?a\)?\s*(?:BNS|IPC)?"
BNS_106_1_PATTERN = r"106\s*\(?1?\)?\s*(?:BNS|IPC)?"
BNS_324_PATTERN = r"324\s*(?:BNS|IPC)?"
```

---

## Validation Process

### Step 1: Extract PDF Text

- System extracts all text from downloaded FIR PDF
- Handles all pages

### Step 2: Search for BNS Sections

- System searches entire text for BNS section patterns
- Case-insensitive matching
- Handles whitespace and bracket variations

### Step 3: Decision

```
Found BNS 281?     → ✓ VALID
Found BNS 125(a)?  → ✓ VALID
Found BNS 106(1)?  → ✓ VALID
Found BNS 324?     → ✓ VALID
Found NONE?        → ✗ INVALID - SKIP
```

### Step 4: Process or Skip

- **Valid**: Extract data and add to Excel report
- **Invalid**: Log rejection reason and skip

---

## Usage in Code

### Basic Validation

```python
from keyword_checker import KeywordValidator

validator = KeywordValidator()
result = validator.validate_pdf("path/to/fir.pdf")

if result['valid']:
    print(f"Valid FIR! Sections: {result['sections_found']}")
else:
    print(f"Invalid FIR! Reason: {result['reason']}")
```

### Result Dictionary Format

```python
{
    'valid': True,              # Boolean - is valid?
    'mode': 'bns',              # Validation mode used
    'sections_found': [         # List of found sections
        {
            'section': '281',
            'name': 'Rash Driving'
        }
    ],
    'reason': 'Contains target BNS sections: [...]'
}
```

### Batch Validation

```python
validator = KeywordValidator()
valid_pdfs, invalid_pdfs = validator.validate_multiple_pdfs(pdf_list)

for pdf_path, result in valid_pdfs:
    print(f"✓ {pdf_path} - {result['reason']}")

for pdf_path, result in invalid_pdfs.items():
    print(f"✗ {pdf_path} - {result['reason']}")
```

---

## Validation Output

### Console Output

During processing, you'll see:

```
Validating: FIR_20260519_120000_fir.pdf
✓ PDF validated (bns): FIR_20260519_120000_fir.pdf - Contains target BNS sections: [{'section': '281', 'name': 'Rash Driving'}]

Validating: FIR_20260519_120001_fir.pdf
✗ PDF validation failed (bns): FIR_20260519_120001_fir.pdf - No target BNS sections found (281, 125(a), 106(1), 324)
```

### Logging

Each validation decision is logged to `fir_processing.log`:

```
2026-05-19 12:00:01 - INFO - Validating: FIR_20260519_120000_fir.pdf
2026-05-19 12:00:02 - INFO - PDF path contains BNS sections: ['Rash Driving']
2026-05-19 12:00:03 - INFO - Validation results: 1 valid, 1 invalid
```

---

## Processing Flow

```
Downloaded PDF
    ↓
Extract Text
    ↓
Search for BNS Sections
    ├─ Found 281/125(a)/106(1)/324?
    │   ├─ YES → Valid
    │   │   └─ Extract Data
    │   │       ↓
    │   │   Add to Excel
    │   │
    │   └─ NO → Invalid
    │       └─ Skip & Log
    │
Result: Excel with only
        valid FIRs
```

---

## Examples

### Example 1: Valid FIR (Rash Driving)

**PDF Contains**:

```
FIR No. 0233/2026
Police Station: Agar
District: Agar Malwa

Sections:
281 BNS - Rash Driving
...
```

**Result**: ✓ VALID - Contains 281 BNS
**Action**: Extract and include in report

---

### Example 2: Valid FIR (Multiple Sections)

**PDF Contains**:

```
FIR No. 0245/2026
Police Station: Indore
District: Indore

Sections:
281 BNS - Rash Driving
125(a) BNS - Causing Hurt
...
```

**Result**: ✓ VALID - Contains 281 and 125(a) BNS
**Action**: Extract and include in report

---

### Example 3: Invalid FIR

**PDF Contains**:

```
FIR No. 0200/2026
Police Station: Ujjain
District: Ujjain

Sections:
506 IPC - Criminal Intimidation
500 IPC - Defamation
...
```

**Result**: ✗ INVALID - No target BNS sections
**Action**: Skip and log

---

## Switching Validation Modes

### Mode 1: BNS Section Validation (Recommended)

**File**: `config.py`

```python
VALIDATION_MODE = "bns"
TARGET_BNS_SECTIONS = ["281", "125(a)", "106(1)", "324"]
```

**When to use**:

- Processing accident/injury FIRs
- Focus on specific crime types
- More restrictive filtering

---

### Mode 2: Keyword Validation (Legacy)

**File**: `config.py`

```python
VALIDATION_MODE = "keywords"
REQUIRED_KEYWORDS = ["FIR", "Police Station", "thana", "Date", "Section"]
```

**When to use**:

- Broader FIR acceptance
- Less restrictive filtering
- Backward compatibility

---

## Customization

### Add New BNS Sections

Edit `config.py`:

```python
TARGET_BNS_SECTIONS = [
    "281",      # Rash Driving
    "125(a)",   # Injuries
    "106(1)",   # Death
    "324",      # Property Damage
    "507",      # Criminal Intimidation (ADD)
    "420",      # Cheating (ADD)
]
```

Edit `patterns.py`:

```python
# Add new patterns
BNS_507_PATTERN = r"507\s*(?:BNS|IPC)?"
BNS_420_PATTERN = r"420\s*(?:BNS|IPC)?"

# Update VALID_BNS_SECTIONS
VALID_BNS_SECTIONS = {
    "281": {...},
    "125(a)": {...},
    "106(1)": {...},
    "324": {...},
    "507": {"name": "Criminal Intimidation", "pattern": BNS_507_PATTERN},
    "420": {"name": "Cheating", "pattern": BNS_420_PATTERN},
}
```

---

## Troubleshooting

### Issue: All FIRs Rejected

**Problem**: No FIRs passing validation

**Solutions**:

1. Check if BNS sections actually exist in FIRs
2. Verify section format matches patterns
3. Check if PDFs are properly extracted
4. Try keyword validation mode temporarily
5. Check log file for details

**Debug**:

```python
# Check what text was extracted
import pdfplumber
with pdfplumber.open("pdf_path") as pdf:
    text = pdf.pages[0].extract_text()
    print(text)

# Check if patterns match
import re
pattern = r"281\s*(?:BNS|IPC)?"
if re.search(pattern, text, re.IGNORECASE):
    print("Pattern matches!")
```

### Issue: Pattern Not Matching

**Problem**: Section exists in PDF but not detected

**Solution**:

1. Check exact format in PDF
2. Update pattern in `patterns.py`
3. Test pattern with regex tool
4. Add more variations

**Example Fix**:

```python
# Old pattern
BNS_281_PATTERN = r"281\s*(?:BNS|IPC)?"

# Enhanced pattern
BNS_281_PATTERN = r"28\s*1\s*(?:BNS|IPC)?|two hundred eighty one"
```

---

## Statistics

### Typical Validation Results

For batch of 100 FIRs:

```
Downloaded: 100 PDFs
Validated: 65 FIRs (65%)
  ├─ 281 BNS: 25 FIRs
  ├─ 125(a) BNS: 20 FIRs
  ├─ 106(1) BNS: 12 FIRs
  └─ 324 BNS: 8 FIRs

Rejected: 35 FIRs (35%)
  └─ Reason: No target BNS sections

Final Report: 65 records
```

---

## Best Practices

1. **Always enable logging**: Monitor which FIRs are rejected
2. **Regular pattern updates**: Adjust patterns based on real data
3. **Batch test**: Test with sample FIRs first
4. **Document changes**: Keep notes on pattern modifications
5. **Monitor validation rate**: Track acceptance/rejection ratio

---

## Command Reference

```bash
# Run with BNS validation (default)
python main.py

# Check validation in logs
grep "PDF validated\|PDF validation failed" fir_processing.log

# Count rejections
grep "No target BNS sections" fir_processing.log | wc -l

# See all validation details
grep -i "validat" fir_processing.log
```

---

**Version**: 1.0
**Last Updated**: 2026-05-19
**Status**: Active ✓
