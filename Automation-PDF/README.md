# FIR Link Processing and Excel Reporting System

A production-ready Python system that automatically processes FIR (First Information Report) links from the MP Police portal, downloads PDFs, extracts data, and generates a comprehensive Excel report.

## Overview

This system automates the entire FIR processing workflow:

- **Accept**: Users provide FIR links from MP Police portal
- **Download**: Automatically downloads PDFs using Playwright browser automation
- **Extract**: Extracts structured FIR data from PDFs
- **Validate**: Validates data quality and consistency
- **Report**: Generates one master Excel report

## Key Features

✓ **Automated PDF Download**: Uses Playwright to navigate portal and download PDFs
✓ **No Manual Handling**: Users only paste links - no PDF uploading needed
✓ **BNS Section Validation**: Filters FIRs by specific BNS sections (281, 125(a), 106(1), 324)
✓ **Batch Processing**: Process multiple FIRs simultaneously
✓ **Data Extraction**: Intelligent extraction of FIR fields and vehicle numbers
✓ **Delay Calculation**: Automatically calculates delay days between accident and FIR
✓ **Excel Report**: Generates professional Excel report with formatting and hyperlinks
✓ **Error Handling**: Safely handles failures and continues processing
✓ **Modular Design**: Clean, extensible architecture for future enhancements
✓ **OCR Ready**: Structure supports future OCR integration

## Tech Stack

- **Python 3.8+**
- **Playwright**: Browser automation for PDF downloads
- **pdfplumber**: PDF text extraction
- **PyMuPDF**: Advanced PDF processing
- **pandas**: Data manipulation
- **openpyxl**: Excel file creation and formatting
- **asyncio**: Asynchronous processing for performance

## Project Structure

```
Automation-PDF/
├── temp_pdfs/              # Temporary PDF storage
├── output/                 # Output Excel reports
├── main.py                 # Main orchestrator
├── playwright_downloader.py # PDF download automation
├── keyword_checker.py      # FIR validation
├── extractor.py            # Data extraction
├── calculations.py         # Delay day calculations
├── pdf_namer.py            # PDF naming system
├── excel_writer.py         # Excel report generation
├── patterns.py             # Regex patterns
├── config.py               # Configuration
├── utils.py                # Utility functions
├── requirements.txt        # Dependencies
└── README.md               # This file
```

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Setup

1. **Clone or extract the project**:

```bash
cd Automation-PDF
```

2. **Create virtual environment** (optional but recommended):

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. **Install dependencies**:

```bash
pip install -r requirements.txt
```

4. **Install Playwright browsers**:

```bash
python -m playwright install
```

## Usage

### Running the System

```bash
python main.py
```

### Input Format

The system accepts FIR links in the following format:

```
https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=...
https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=...
https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=...
```

You can:

- Paste one link per line
- Use comma-separated links
- Mix both formats

### Step-by-Step Process

1. **Start the system**:

   ```bash
   python main.py
   ```

2. **Paste FIR links**:
   - Copy-paste links from MP Police portal
   - Press Enter twice when done

3. **Wait for processing**:
   - System downloads PDFs
   - Validates FIR documents
   - Extracts data
   - Generates Excel report

4. **Access results**:
   - Excel report: `output/FIR_Master_Report.xlsx`
   - Logs: `fir_processing.log`

## Output

### Excel Report Format

**File**: `output/FIR_Master_Report.xlsx`

**Columns**:

1. **No.** - Row number
2. **Court Name** - District/Court name
3. **Police Station Name** - Police station (thana)
4. **FIR No.** - FIR number with year (e.g., 0233/2026)
5. **Vehicle Number** - Extracted vehicle number
6. **IPC Under Section** - IPC sections involved
7. **FIR Date** - Date FIR was filed
8. **Accident Date** - Date of accident/incident
9. **Delay Day** - Days between accident and FIR filing
10. **Source Link** - Clickable link to original FIR (text: "Open FIR")
11. **PDF Name** - Auto-generated PDF identifier
12. **thana** - Police station name
13. **dist** - District/Court name

### Example Output

| No. | Court Name | Police Station | FIR No.   | Vehicle | IPC Section | FIR Date   | Accident Date | Delay Day | Source Link   | PDF Name                             | thana | dist       |
| --- | ---------- | -------------- | --------- | ------- | ----------- | ---------- | ------------- | --------- | ------------- | ------------------------------------ | ----- | ---------- |
| 1   | Agar Malwa | Agar           | 0233/2026 | MPN1234 | 406, 420    | 15/03/2026 | 10/03/2026    | 5         | [Open FIR](#) | 0233/2026 thana agar dist Agar Malwa | agar  | Agar Malwa |

## FIR Validation - BNS Sections

The system validates FIRs based on **BNS (Bharatiya Nyaya Sanhita) sections**. Only FIRs containing target BNS sections are processed:

### Target BNS Sections

- **281 BNS** - Rash Driving
- **125(a) BNS** - Injuries/Fracture
- **106(1) BNS** - Death
- **324 BNS** - Property Damage

### Validation Logic

```
IF FIR contains ANY of (281, 125(a), 106(1), 324):
    ✓ ACCEPT - Process and include in report
ELSE:
    ✗ REJECT - Skip entirely
```

### Supported Formats

The system recognizes variations such as:

- `281`, `281 BNS`, `281 IPC`
- `125(a)`, `125 (a)`, `125a`, `125(a) BNS`
- `106(1)`, `106 (1)`, `106 1`, `106(1) BNS`
- `324`, `324 BNS`, `324 IPC`

**For complete BNS validation details, see [BNS_VALIDATION.md](BNS_VALIDATION.md)**

## Configuration

Edit `config.py` to customize:

```python
# Validation mode: "bns" (recommended) or "keywords"
VALIDATION_MODE = "bns"

# Target BNS sections for validation
TARGET_BNS_SECTIONS = [
    "281",      # Rash Driving
    "125(a)",   # Injuries / Fracture
    "106(1)",   # Death
    "324",      # Property Damage
]

# Playwright settings
PLAYWRIGHT_TIMEOUT = 60000          # 60 seconds
PAGE_LOAD_TIMEOUT = 45000           # 45 seconds
MAX_PDF_WAIT_TIME = 30000           # 30 seconds

# Processing
BATCH_SIZE = 5                       # Concurrent downloads
CLEANUP_TEMP_FILES = True            # Delete temp PDFs after processing
```

## Data Extraction

### Type 1: Label-Based Fields

Automatically extracted from FIR document:

- Court Name (District)
- Police Station Name
- FIR Number and Year
- IPC Sections
- FIR Date
- Accident Date

### Type 2: Deep Content Search

- **Vehicle Number**: Extracted using advanced regex from entire FIR text

### Missing Fields

If a field cannot be extracted:

- Left blank in Excel
- System continues processing
- No errors blocking other data

## Error Handling

The system handles:

- ✓ Broken or invalid links
- ✓ PDF download timeouts
- ✓ Invalid FIR documents
- ✓ Missing extraction fields
- ✓ Network issues
- ✓ File system errors

All errors are logged to `fir_processing.log` while processing continues.

## Logging

Detailed logs are written to:

- **Console**: Real-time progress output
- **File**: `fir_processing.log` (rotating, max 10MB)

Log levels: `INFO`, `WARNING`, `ERROR`

## Performance

- **Single FIR**: ~30-45 seconds
- **Batch of 10**: ~5-10 minutes
- **Batch of 100**: ~45-60 minutes

Performance depends on:

- Internet connection speed
- Portal server response time
- PDF file sizes
- System resources

## Troubleshooting

### Issue: No PDFs downloading

**Solution**:

- Check internet connection
- Verify FIR links are valid
- Check browser popup blockers
- Ensure Playwright is installed: `python -m playwright install`

### Issue: Data not extracting properly

**Solution**:

- Check if PDF is valid FIR document
- Verify PDF text extraction works: test with `pdfplumber`
- Check regex patterns in `patterns.py`

### Issue: Excel file not created

**Solution**:

- Ensure `output/` directory exists and is writable
- Check file permissions
- Verify at least one valid FIR was processed

### Issue: Vehicle number not found

**Solution**:

- Vehicle number may not be in extracted text
- Leave blank (expected behavior)
- Check if OCR needed for scanned PDFs

## Advanced Usage

### Programmatic API

```python
import asyncio
from main import FIRProcessingSystem

async def process_firs():
    system = FIRProcessingSystem()
    fir_links = [
        "https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=...",
        "https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=...",
    ]

    success = await system.process_fir_links(fir_links)
    system.print_summary()

asyncio.run(process_firs())
```

### Custom Output Path

```python
from pathlib import Path
from excel_writer import create_fir_excel_report

output_file = Path("custom_report.xlsx")
create_fir_excel_report(fir_records, source_links, output_file)
```

## Future Enhancements

- [ ] OCR support for scanned PDFs
- [ ] API endpoint for integration
- [ ] Web UI for easier use
- [ ] Database integration
- [ ] Email report distribution
- [ ] Scheduled batch processing
- [ ] Advanced filtering and search
- [ ] Report templates

## Development

### Running Tests

```bash
python -m pytest tests/
```

### Code Quality

```bash
# Format code
black *.py

# Lint
pylint *.py

# Type checking
mypy *.py
```

## Performance Tips

1. **Batch Processing**: Process multiple FIRs together
2. **Network**: Use stable internet connection
3. **System**: Ensure sufficient RAM (2GB minimum)
4. **Temp Files**: Cleanup enabled by default

## Known Limitations

- Works only with MP Police portal (easily adaptable for other portals)
- Requires JavaScript-enabled browser (Playwright handles this)
- May timeout on slow networks
- Vehicle numbers in images won't be extracted (OCR needed)
- Some older FIRs may have different formats

## Support

For issues or questions:

1. Check logs: `fir_processing.log`
2. Review configuration: `config.py`
3. Check patterns: `patterns.py`
4. Enable debug mode in logging

## License

[Add your license here]

## Author

[Add author information]

## Changelog

### Version 1.0.0

- Initial production release
- Playwright-based PDF download
- Full FIR data extraction
- Excel report generation
- Error handling and logging

## Contributing

[Add contribution guidelines]

---

**Last Updated**: 2026-05-18
**Version**: 1.0.0
**Status**: Production Ready ✓
