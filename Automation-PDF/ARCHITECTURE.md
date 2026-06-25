# System Architecture

## Overview

## Architecture Layers

```
┌─────────────────────────────────────────────────────┐
│                   USER INTERFACE                     │
│              (Console Input / Output)                │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────────┐
│           ORCHESTRATION LAYER (main.py)             │
│    - Coordinates workflow                           │
│    - Manages error handling                         │
│    - Provides summary reporting                     │
└──────┬─────────────┬─────────────┬─────────────┬──┘
       │             │             │             │
┌──────┴──────┐  ┌───┴────────┐  ┌──┴──────────┐│┌───┴─────────┐
│ DOWNLOAD    │  │ VALIDATION │  │ EXTRACTION ││ │ REPORTING   │
│ LAYER       │  │ LAYER      │  │ LAYER      ││ │ LAYER       │
│             │  │            │  │            ││ │             │
│playwright_  │  │keyword_    │  │extractor.  ││ │excel_       │
│downloader   │  │checker     │  │patterns    ││ │writer       │
│             │  │            │  │calculations││ │pdf_namer    │
└──────┬──────┘  └───┬────────┘  └──┬─────────┘│ └───┬─────────┘
       │             │             │          │     │
└──────┴─────────────┴─────────────┴──────────┴─────┘
               │
        ┌──────┴───────┐
        │ SUPPORT      │
        │ - config.py  │
        │ - utils.py   │
        │ - patterns.py│
        └──────────────┘
```

## Module Descriptions

### 1. Main Orchestration (`main.py`)

**Responsibility**: Coordinate the entire workflow

**Components**:

- `FIRProcessingSystem`: Main orchestrator class
- `get_fir_links_from_input()`: User input handler
- Workflow coordination and error management

**Data Flow**:

```
User Input
    ↓
Validate Links
    ↓
Download PDFs
    ↓
Validate PDFs
    ↓
Extract Data
    ↓
Generate Report
```

### 2. Download Layer (`playwright_downloader.py`)

**Responsibility**: Automated PDF download from FIR portal

**Key Features**:

- Async Playwright browser automation
- PDF download handling
- Timeout management
- Error recovery

**Method**: UI Automation

```
1. Open FIR link in browser
2. Wait for report viewer
3. Click Export button
4. Click PDF option
5. Capture download
6. Save to temp_pdfs/
```

### 3. Validation Layer (`keyword_checker.py`)

**Responsibility**: Validate FIRs using BNS section matching

**Validation Modes**:

**Mode 1: BNS Section Validation (Default)**

1. Extract text from PDF
2. Search for target BNS sections
3. Accept if ANY section found (281, 125(a), 106(1), 324)
4. Reject if NONE found

**Mode 2: Legacy Keyword Validation**

1. Extract text from PDF
2. Check for required keywords
3. Accept if 3+ keywords found
4. Reject otherwise

**BNS Sections Checked**:

- 281 BNS (Rash Driving)
- 125(a) BNS (Injuries/Fracture)
- 106(1) BNS (Death)
- 324 BNS (Property Damage)

**Supported Formats**:

```
281, 281 BNS, 281 IPC
125(a), 125 (a), 125a, 125(a) BNS
106(1), 106 (1), 106 1
324, 324 BNS, 324 IPC
```

### 4. Extraction Layer (`extractor.py`, `patterns.py`)

**Responsibility**: Extract structured data from PDFs

**Extraction Methods**:

**Type 1: Label-Based Fields**

- Court Name
- Police Station Name
- FIR Number & Year
- IPC Sections
- FIR Date
- Accident Date

**Type 2: Deep Content Search**

- Vehicle Number (regex-based, searches entire text)

**Data Structure**:

```python
{
    'fir_no': '0233/2026',
    'court_name': 'Agar Malwa',
    'police_station_name': 'Agar',
    'ipc_section': '406, 420',
    'fir_date': '15/03/2026',
    'accident_date': '10/03/2026',
    'vehicle_number': 'MP01AB1234',
}
```

### 5. Calculations Layer (`calculations.py`)

**Responsibility**: Date parsing and delay calculations

**Features**:

- Multi-format date parsing
- Handles DD/MM/YYYY, DD-MM-YYYY, etc.
- Delay day calculation
- Date validation

**Calculation**:

```
Delay Days = FIR Date - Accident Date
```

### 6. Naming Layer (`pdf_namer.py`)

**Responsibility**: Generate standardized PDF names

**Format**:

```
FIR_No thana PoliceStation dist CourtName
Example: 0233/2026 thana agar dist Agar malva
```

### 7. Reporting Layer (`excel_writer.py`)

**Responsibility**: Create formatted Excel reports

**Features**:

- Professional styling
- Header formatting
- Hyperlinked source links
- Column width optimization
- Data validation

**Output**:

```
FIR_Master_Report.xlsx
├── Header row (blue background, white text)
├── Data rows with borders
├── Hyperlinked FIR URLs
└── Auto-sized columns
```

## Data Flow Diagram

```
┌─────────────────────┐
│   USER PASTE LINKS  │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│    VALIDATE LINKS                       │
│    - Check format                       │
│    - Verify portal URL                  │
└──────────┬──────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│    DOWNLOAD PDFs (Playwright)           │
│    - Open in browser                    │
│    - Click export                       │
│    - Save to temp_pdfs/                 │
└──────────┬──────────────────────────────┘
           │ (for each PDF)
           ▼
    ┌──────────────────┐
    │ VALIDATE PDF     │
    │ - Check keywords │
    │ - Min 3 matches  │
    └─────┬────────────┘
          │
      ┌───┴────┐
      │ VALID  │ INVALID
      ▼        ▼
  Continue   Skip (Log)
      │
      ▼
┌──────────────────────────────────────────┐
│    EXTRACT DATA                          │
│    - Label-based fields                  │
│    - Deep search (vehicle)               │
│    - Date parsing                        │
└──────────┬───────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────┐
│    CALCULATE                             │
│    - Delay days                          │
│    - Generate PDF name                   │
│    - Format dates                        │
└──────────┬───────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────┐
│    BUILD EXCEL ROW                       │
│    - All 13 columns                      │
│    - Add hyperlink                       │
└──────────┬───────────────────────────────┘
           │
           ▼ (repeat for all PDFs)
┌──────────────────────────────────────────┐
│    CREATE EXCEL FILE                     │
│    - Format header                       │
│    - Apply styles                        │
│    - Set column widths                   │
│    - Create hyperlinks                   │
└──────────┬───────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────┐
│    OUTPUT REPORT                         │
│    output/FIR_Master_Report.xlsx         │
└──────────────────────────────────────────┘
```

## Component Interaction

### Download → Validation

```
playwright_downloader.py
    ↓ (returns PDF paths)
keyword_checker.py
    ↓ (validates)
    → valid_pdfs (for extraction)
    → invalid_pdfs (logged)
```

### Validation → Extraction

```
keyword_checker.py (validated PDFs)
    ↓
extractor.py
    ├─ patterns.py (regex extraction)
    └─ calculations.py (date parsing)
    ↓ (returns FIR data)
excel_writer.py
```

### Extraction → Reporting

```
extractor.py (FIR data)
    ├─ pdf_namer.py (generates PDF name)
    ├─ calculations.py (delay days)
    └─ excel_writer.py (creates rows)
    ↓
EXCEL FILE with all columns
```

## Configuration Management

```
config.py
├── Paths (temp_pdfs, output)
├── Timeouts (Playwright, PDF download)
├── Keywords (validation)
├── Excel columns
├── Batch settings
└── Logging settings

utils.py
├── Logging setup
├── File cleanup
├── Input validation
└── Summary printing
```

## Error Handling Strategy

```
┌─ Download Error
│  └─ Log & Continue (next link)
│
├─ PDF Not Found
│  └─ Log & Continue
│
├─ Validation Fails
│  └─ Skip (don't extract)
│
├─ Extraction Error
│  └─ Log & Continue (leave blank)
│
├─ Excel Creation Error
│  └─ Report Failure
│
└─ Network Timeout
   └─ Retry (Playwright handles)
```

## Performance Characteristics

### Time Complexity

- Single FIR: O(n) where n = extraction operations
- Batch: O(k\*n) where k = number of FIRs

### Space Complexity

- PDF Storage: O(total_pdf_size)
- Memory: O(fir_records) for DataFrame

### Scalability

- Linear scaling with FIR count
- Batch processing optimizes throughput
- Async operations improve responsiveness

## Security Considerations

1. **PDF Handling**: Temp files cleaned automatically
2. **User Input**: Links validated before use
3. **Network**: HTTPS enforced by portal
4. **File Permissions**: Output directory access controlled
5. **Logging**: Sensitive data not logged
6. **Error Messages**: Safe, no stack traces exposed

## Deployment Architecture

### Local Development

```
Automation-PDF/
├── Source code
├── Temp files (auto-created)
└── Output files
```

### Production

```
/app/fir_system/
├── Source (read-only)
├── /tmp/fir_processing/
│   └── Temp PDFs (cleaned up)
├── /data/fir_reports/
│   └── Excel output
└── /var/log/fir_system/
    └── Logs
```

## Future Architecture Enhancements

### Phase 2: API Layer

```
FastAPI application
    ├─ POST /process (submit links)
    ├─ GET /status (check status)
    └─ GET /report (download Excel)
```

### Phase 3: Database

```
PostgreSQL
    ├── FIR records
    ├── Processing history
    └── Error tracking
```

### Phase 4: OCR Support

```
Tesseract/EasyOCR
    └─ Enhanced extraction for scanned PDFs
```

### Phase 5: Web UI

```
React/Vue frontend
    ├─ Link input form
    ├─ Progress tracking
    └─ Report preview
```

## Testing Architecture

```
tests/
├── unit/
│   ├── test_extractor.py
│   ├── test_patterns.py
│   ├── test_calculations.py
│   └── test_excel_writer.py
│
├── integration/
│   ├── test_workflow.py
│   └── test_end_to_end.py
│
└── fixtures/
    ├── sample_pdfs/
    └── test_data.json
```

## Monitoring and Observability

### Logs

- Console output (real-time)
- File logs (persistent)
- Rotating logs (max 10MB)

### Metrics

- PDFs downloaded
- PDFs validated
- Extraction success rate
- Processing time

### Error Tracking

- Detailed error logs
- Error categorization
- Recovery strategies

---

**Architecture Version**: 1.0
**Last Updated**: 2026-05-18
**Status**: Production Ready
