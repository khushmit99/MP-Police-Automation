# Project Files Reference

## Complete File Structure

```
Automation-PDF/
├── 📄 README.md                    # Main documentation
├── 📄 QUICK_START.md               # Quick start guide (5 mins)
├── 📄 ARCHITECTURE.md              # System architecture & design
├── 📄 CONFIG_EXAMPLES.md           # Configuration examples
├── 📄 FILES_REFERENCE.md           # This file
│
├── 📂 temp_pdfs/                   # Temporary PDF storage
│   └── .gitkeep                    # Directory placeholder
│
├── 📂 output/                      # Output reports
│   └── .gitkeep                    # Directory placeholder
│
├── ⚙️ CONFIG & SETUP
├── 🐍 requirements.txt              # Python dependencies
├── 🐍 config.py                     # Configuration settings
│
├── 🔧 CORE MODULES
├── 🐍 main.py                       # Main orchestrator (entry point)
├── 🐍 playwright_downloader.py     # Automated PDF download
├── 🐍 keyword_checker.py           # FIR validation
├── 🐍 extractor.py                 # Data extraction
├── 🐍 calculations.py              # Date & delay calculations
├── 🐍 pdf_namer.py                 # PDF naming system
├── 🐍 excel_writer.py              # Excel report generation
│
├── 🎯 SUPPORT MODULES
├── 🐍 patterns.py                   # Regex patterns
├── 🐍 utils.py                      # Utility functions
│
├── 🚀 SCRIPTS
├── 📝 run.bat                       # Quick start (Windows)
├── 📝 run.sh                        # Quick start (Linux/macOS)
│
└── 📋 DOCUMENTATION
    ├── 📄 README.md
    ├── 📄 QUICK_START.md
    ├── 📄 ARCHITECTURE.md
    ├── 📄 CONFIG_EXAMPLES.md
    └── 📄 FILES_REFERENCE.md
```

---

## Module Descriptions

### Entry Point

**`main.py`** - Main orchestrator and entry point

- **Size**: ~400 lines
- **Purpose**: Coordinate entire FIR processing workflow
- **Key Classes**:
  - `FIRProcessingSystem`: Main orchestrator
- **Key Functions**:
  - `process_fir_links()`: Main async processing function
  - `get_fir_links_from_input()`: User input handler
- **Usage**: `python main.py`
- **Dependencies**: All other modules

---

### Core Processing Modules

#### `playwright_downloader.py` - PDF Download

- **Size**: ~250 lines
- **Purpose**: Automated FIR PDF download from portal
- **Key Classes**:
  - `FIRPDFDownloader`: Handles Playwright automation
- **Key Methods**:
  - `initialize()`: Start Playwright browser
  - `download_fir_pdf()`: Download single FIR PDF
  - `download_multiple_pdfs()`: Batch download
- **Technology**: Playwright async
- **Output**: PDF files in `temp_pdfs/`
- **Dependencies**:
  - `playwright`
  - `config`

#### `keyword_checker.py` - PDF Validation

- **Size**: ~300+ lines
- **Purpose**: Validate FIR PDFs using BNS sections or keywords
- **Key Classes**:
  - `KeywordValidator`: Validates FIR documents
- **Key Methods**:
  - `validate_pdf()`: Validate single PDF → Returns Dict
  - `validate_multiple_pdfs()`: Batch validation
  - `_validate_bns_sections()`: BNS validation
  - `_validate_keywords()`: Legacy keyword validation
- **Validation Modes**: BNS sections (primary) or keywords (legacy)
- **BNS Sections**: 281 (Rash Driving), 125(a) (Injuries), 106(1) (Death), 324 (Property Damage)
- **Output**: Dictionary with valid/mode/sections_found/reason
- **Dependencies**:
  - `pdfplumber`
  - `patterns.py`
  - `config`

#### `extractor.py` - Data Extraction

- **Size**: ~280 lines
- **Purpose**: Extract structured data from FIR PDFs
- **Key Classes**:
  - `FIRDataExtractor`: Extracts FIR data
  - `BatchExtractor`: Batch extraction wrapper
- **Key Methods**:
  - `extract_from_pdf()`: Extract all FIR fields
  - `_extract_label_based_fields()`: Label extraction
  - `_extract_vehicle_numbers()`: Vehicle search
- **Output**: Dictionary of FIR data
- **Dependencies**:
  - `pdfplumber`
  - `patterns.py`
  - `calculations.py`

#### `calculations.py` - Date Operations

- **Size**: ~180 lines
- **Purpose**: Date parsing and delay calculations
- **Key Classes**:
  - `DateCalculator`: Date operations
- **Key Methods**:
  - `parse_date()`: Parse various date formats
  - `calculate_delay_days()`: Calculate delay
  - `format_date_for_excel()`: Format for output
- **Supported Formats**: DD/MM/YYYY, DD-MM-YYYY, etc.
- **Output**: Formatted dates and delay days
- **Dependencies**: `datetime`

#### `pdf_namer.py` - PDF Naming

- **Size**: ~120 lines
- **Purpose**: Generate standardized PDF names
- **Key Classes**:
  - `PDFNamer`: Generate PDF names
- **Key Methods**:
  - `generate_pdf_name()`: Create name from FIR data
  - `_sanitize_filename()`: Clean filename
- **Format**: `FIR_No thana PS dist Court`
- **Output**: Standardized PDF name string
- **Dependencies**: `re`

#### `excel_writer.py` - Report Generation

- **Size**: ~320 lines
- **Purpose**: Create formatted Excel reports
- **Key Classes**:
  - `ExcelReportWriter`: Create Excel files
  - `BatchExcelWriter`: Batch writing wrapper
- **Key Methods**:
  - `add_fir_row()`: Add single FIR to report
  - `create_excel_report()`: Create final Excel
  - `_format_excel()`: Apply styling
- **Output**: `output/FIR_Master_Report.xlsx`
- **Columns**: 13 (No., Court, Police Station, FIR No., Vehicle, IPC, FIR Date, Accident Date, Delay Day, Source Link, PDF Name, thana, dist)
- **Dependencies**:
  - `pandas`
  - `openpyxl`
  - `calculations.py`
  - `pdf_namer.py`

---

### Support Modules

#### `config.py` - Configuration

- **Size**: ~110+ lines
- **Purpose**: Central configuration management
- **Key Settings**:
  - Directory paths (temp_pdfs, output)
  - Playwright timeouts
  - **Validation Mode** (BNS or keywords)
  - **Target BNS Sections** (281, 125(a), 106(1), 324)
  - Excel columns
  - Logging settings
  - Batch processing parameters
- **Customization**: Edit this file for environment-specific settings
- **Usage**: Imported by all modules

#### `patterns.py` - Regex Patterns

- **Size**: ~350+ lines
- **Purpose**: Centralized regex patterns for extraction and BNS validation
- **Key Patterns**:
  - FIR number, Year
  - District, Police Station
  - IPC Section, Dates
  - Vehicle number
  - **BNS Sections**: 281, 125(a), 106(1), 324 (with format variations)
- **Key Functions**:
  - `extract_with_pattern()`: Apply regex
  - `extract_multiple_patterns()`: Try multiple patterns
  - `find_all_vehicle_numbers()`: Vehicle search
  - `find_bns_sections()`: Find BNS sections in text
  - `has_valid_bns_section()`: Check for target sections
  - `get_bns_section_names()`: Get found section names
- **BNS Pattern Data**: VALID_BNS_SECTIONS dictionary
- **Customization**: Edit patterns here for different FIR formats
- **Dependencies**: `re`

#### `utils.py` - Utilities

- **Size**: ~200 lines
- **Purpose**: Utility functions and helpers
- **Key Functions**:
  - `setup_logging()`: Configure logging
  - `cleanup_temp_files()`: Delete temporary files
  - `validate_fir_links()`: Validate user input
  - `print_summary()`: Display results
  - `get_file_size()`: Format file sizes
  - `get_fir_number_from_link()`: Parse URL
- **Usage**: Called by main.py and other modules
- **Dependencies**: `logging`, `pathlib`, `shutil`

---

### Configuration Files

#### `requirements.txt` - Dependencies

```
playwright==1.40.0          # Browser automation
pdfplumber==0.10.3         # PDF text extraction
PyMuPDF==1.23.8            # Advanced PDF ops
pandas==2.1.4              # Data manipulation
openpyxl==3.11.0           # Excel file creation
python-dateutil==2.8.2     # Date utilities
pytz==2023.3               # Timezone handling
requests==2.31.0           # HTTP library
```

#### `.gitignore` - Version Control

- Excludes: `__pycache__`, `*.pyc`, `.venv/`, `temp_pdfs/*`, `*.xlsx`, etc.
- Keeps: Source code, documentation, config templates

---

### Quick Start Scripts

#### `run.bat` - Windows Start Script

- **Purpose**: One-click setup and run for Windows
- **Features**:
  - Detects Python installation
  - Creates virtual environment
  - Installs dependencies
  - Installs Playwright browsers
  - Runs the system
- **Usage**: Double-click the file
- **Size**: ~70 lines of batch script

#### `run.sh` - Linux/macOS Start Script

- **Purpose**: One-click setup and run for Unix systems
- **Features**: Same as run.bat but for bash
- **Usage**: `chmod +x run.sh && ./run.sh`
- **Size**: ~60 lines of bash script

---

### Documentation Files

#### `README.md` - Main Documentation

- **Size**: ~400 lines
- **Sections**:
  - Overview and features
  - Installation guide
  - Usage instructions
  - Output format explanation
  - Configuration guide
  - Error handling
  - Troubleshooting
  - Advanced usage
  - Future enhancements
- **Audience**: All users and developers

#### `QUICK_START.md` - Quick Start

- **Size**: ~100 lines
- **Purpose**: Get started in 5 minutes
- **Audience**: New users
- **Contents**:
  - Installation (3 steps)
  - Usage (5 steps)
  - Troubleshooting table
  - Input formats
  - Output location

#### `ARCHITECTURE.md` - System Design

- **Size**: ~400 lines
- **Contents**:
  - Architecture overview
  - Layer descriptions
  - Data flow diagrams
  - Component interactions
  - Error handling strategy
  - Performance characteristics
  - Security considerations
  - Deployment architecture
  - Future enhancements
- **Audience**: Developers and architects

#### `CONFIG_EXAMPLES.md` - Configuration Guide

- **Size**: ~200 lines
- **Contents**:
  - Default configuration
  - Common customizations
  - Environment variables
  - Production deployment
  - Testing configuration
  - Performance tuning
- **Audience**: Administrators and power users

#### `FILES_REFERENCE.md` - This Document

- **Purpose**: Complete file index and reference
- **Audience**: Developers and reference

#### `BNS_VALIDATION.md` - BNS Validation Guide

- **Size**: ~300+ lines
- **Purpose**: Guide for BNS section validation system
- **Contents**:
  - Target BNS sections overview
  - Validation logic explanation
  - Configuration examples
  - Usage in code
  - Validation output format
  - Troubleshooting guide
  - Customization instructions
  - Statistics and examples
- **Audience**: Users and developers using BNS validation

---

## File Statistics

| Category            | Files  | Lines      | Purpose                   |
| ------------------- | ------ | ---------- | ------------------------- |
| **Entry Points**    | 1      | 400        | Main orchestration        |
| **Core Modules**    | 6      | 1,500+     | Main functionality        |
| **Support Modules** | 2      | 450        | Utilities and patterns    |
| **Config**          | 2      | 160        | Settings and dependencies |
| **Scripts**         | 2      | 130        | Quick start automation    |
| **Documentation**   | 6      | 1,500+     | Guides and references     |
| **Total**           | **19** | **~4,500** | **Production system**     |

---

## Module Dependencies Graph

```
main.py
├── playwright_downloader.py
│   ├── config.py
│   └── asyncio
│
├── keyword_checker.py
│   ├── config.py
│   └── pdfplumber
│
├── extractor.py
│   ├── patterns.py
│   │   └── re
│   ├── calculations.py
│   │   └── datetime
│   └── pdfplumber
│
├── excel_writer.py
│   ├── calculations.py
│   ├── pdf_namer.py
│   ├── config.py
│   ├── pandas
│   ├── openpyxl
│   └── pathlib
│
└── utils.py
    ├── config.py
    ├── logging
    ├── pathlib
    └── shutil

config.py
└── pathlib

patterns.py
└── re
```

---

## File Modification Guidelines

### Safe to Modify

- ✅ `config.py` - Configuration values
- ✅ `patterns.py` - Regex patterns
- ✅ `utils.py` - Add new utilities

### Requires Testing

- ⚠️ `extractor.py` - Data extraction logic
- ⚠️ `calculations.py` - Date calculations
- ⚠️ `excel_writer.py` - Report format

### Critical (Test Thoroughly)

- 🔴 `main.py` - Workflow coordination
- 🔴 `playwright_downloader.py` - PDF download
- 🔴 `keyword_checker.py` - Validation

### Don't Modify Without Reason

- 🚫 `requirements.txt` - Dependency versions
- 🚫 Documentation files (unless updating)

---

## Adding New Features

### Add New Field Extraction

1. Edit `patterns.py` - Add regex pattern
2. Edit `extractor.py` - Add extraction method
3. Edit `excel_writer.py` - Add column
4. Edit `config.py` - Update EXCEL_COLUMNS
5. Test with sample PDFs

### Add New Processing Step

1. Create new module in root directory
2. Import in `main.py`
3. Add to `FIRProcessingSystem` class
4. Update workflow in `process_fir_links()`
5. Add error handling

### Add New Output Format

1. Create new writer class (e.g., `csv_writer.py`)
2. Implement same interface as `ExcelReportWriter`
3. Import in `main.py`
4. Add option to orchestrator
5. Test output format

---

## Testing Files to Add

```
tests/
├── __init__.py
├── test_patterns.py          # Regex pattern tests
├── test_extractor.py         # Extraction tests
├── test_calculations.py      # Date calculation tests
├── test_excel_writer.py      # Excel generation tests
├── test_integration.py       # End-to-end tests
└── fixtures/
    ├── sample_fir.pdf
    ├── invalid_pdf.pdf
    └── test_data.json
```

---

## Size Summary

| File                     | Size       | Purpose       |
| ------------------------ | ---------- | ------------- |
| main.py                  | ~400 L     | Orchestration |
| playwright_downloader.py | ~250 L     | Download      |
| extractor.py             | ~280 L     | Extraction    |
| excel_writer.py          | ~320 L     | Reporting     |
| patterns.py              | ~250 L     | Patterns      |
| keyword_checker.py       | ~150 L     | Validation    |
| calculations.py          | ~180 L     | Math          |
| utils.py                 | ~200 L     | Helpers       |
| pdf_namer.py             | ~120 L     | Naming        |
| config.py                | ~80 L      | Config        |
| **Total**                | **~2,200** | **Core code** |

---

## Next Steps for Developers

1. **Understand Architecture**: Read `ARCHITECTURE.md`
2. **Review Config**: Check `config.py` for settings
3. **Examine Patterns**: See `patterns.py` for extraction logic
4. **Test Locally**: Use `run.bat` or `run.sh`
5. **Read Code**: Start with `main.py`, then dive into modules
6. **Customize**: Modify patterns for different FIR formats
7. **Extend**: Add new modules for new features

---

**Document Version**: 1.0
**Last Updated**: 2026-05-18
**Status**: Complete and accurate for v1.0.0
