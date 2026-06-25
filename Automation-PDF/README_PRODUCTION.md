# FIR Processing System - Production Guide

## Installation

**Python**: 3.10+ recommended

**Required packages** (run from project root):
```bash
pip install -r requirements.txt
```

**Playwright** (browser automation for PDF download):
```bash
python -m playwright install chromium
```

**Tesseract OCR** (required for Hindi location fields):
- Install Tesseract 5.x with Hindi language pack
- Recommended path: `C:\Program Files\Tesseract-OCR\tesseract.exe`
- Verify Hindi support:
  ```bash
  tesseract --list-langs
  ```
  Must include `hin`.

## Usage (Production)

```bash
python main.py
```

### Input
- Place FIR links (one per line) in:
  ```
  input/links.txt
  ```
- Example:
  ```
  https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=...
  https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=...
  ```

### Output
- Final report: `output/FIR_Master_Report.xlsx`
- Failed links: `logs/failed_links.csv`
- Processing log: `fir_processing.log`

## Behavior
- Every link is processed independently.
- If one FIR fails → error is logged → processing continues.
- Batch never stops because of a single bad link.
- Success rates for all 8 fields are printed at the end.

## Common Troubleshooting

1. **"No module named 'fitz'"** or PyMuPDF errors
   - Reinstall: `pip install pymupdf`

2. **Tesseract not found / Hindi OCR fails**
   - Confirm tesseract.exe is in PATH or update the path in `extractor.py`

3. **Playwright timeout on download**
   - Check internet / portal availability
   - Some links may legitimately fail (logged in failed_links.csv)

4. **Low extraction rates on Court/PS/District**
   - These rely on OCR. Ensure the PDF actually has a readable header image.

## Supported Fields (verified in production)
- FIR No
- IPC / BNS
- FIR Date
- Accident Date
- Vehicle Number
- Court Name
- Police Station Name
- District

## Support
For production issues, refer to `logs/failed_links.csv` and `fir_processing.log` first.
