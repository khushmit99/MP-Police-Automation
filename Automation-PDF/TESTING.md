# Testing Guide

## Before You Start

- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Install Playwright browsers: `python -m playwright install`
- Have valid FIR links from MP Police portal ready

---

## Test Scenarios

### Test 1: Single FIR Link (5 minutes)

**Purpose**: Verify basic functionality

**Steps**:

1. Run: `python main.py`
2. Paste this type of link:
   ```
   https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=123456
   ```
3. Press Enter twice
4. Wait for completion

**Expected Output**:

- 1 PDF downloaded
- 1 PDF validated
- 1 FIR record extracted
- Excel file created: `output/FIR_Master_Report.xlsx`

**Success Criteria**:

- [x] PDF downloaded to `temp_pdfs/`
- [x] Excel file created
- [x] Excel has 13 columns
- [x] Excel has 1 data row

---

### Test 2: Multiple FIR Links (10 minutes)

**Purpose**: Test batch processing

**Steps**:

1. Run: `python main.py`
2. Paste multiple links:
   ```
   https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=123456
   https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=234567
   https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=345678
   ```
3. Press Enter twice
4. Wait for completion

**Expected Output**:

- 3 PDFs downloaded
- 3 PDFs validated
- 3 FIR records extracted
- Excel with 3 rows

**Success Criteria**:

- [x] All PDFs downloaded
- [x] Excel has 3 data rows
- [x] All source links are clickable
- [x] Delay days calculated

---

### Test 3: Invalid Link Handling (3 minutes)

**Purpose**: Test error handling

**Steps**:

1. Run: `python main.py`
2. Mix valid and invalid links:
   ```
   https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=123456
   https://invalid-url.com/fir
   https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=234567
   ```
3. Press Enter twice

**Expected Behavior**:

- Invalid link is skipped
- Valid links are processed
- 2 records in final Excel
- Error logged to `fir_processing.log`

**Success Criteria**:

- [x] Invalid link ignored
- [x] Valid links processed
- [x] Error in log
- [x] Excel created with 2 records

---

### Test 4: Data Extraction Verification (15 minutes)

**Purpose**: Verify extracted data quality

**Steps**:

1. Process 1-3 FIRs
2. Open output Excel file
3. Check each column

**Verification Checklist**:

| Column         | Expected               | Actual | ✓   |
| -------------- | ---------------------- | ------ | --- |
| No.            | 1, 2, 3...             |        |     |
| Court Name     | District name          |        |     |
| Police Station | Station/thana name     |        |     |
| FIR No.        | XXXX/YYYY format       |        |     |
| Vehicle        | Plate number or blank  |        |     |
| IPC Section    | Section numbers        |        |     |
| FIR Date       | DD/MM/YYYY             |        |     |
| Accident Date  | DD/MM/YYYY             |        |     |
| Delay Day      | Number (days)          |        |     |
| Source Link    | Hyperlinked "Open FIR" |        |     |
| PDF Name       | Auto-generated name    |        |     |
| thana          | Police station         |        |     |
| dist           | District               |        |     |

---

### Test 5: Link Input Formats (2 minutes)

**Purpose**: Test different input formats

**Test Case A - One per Line**:

```
https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=123456
https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=234567
```

**Test Case B - Comma Separated**:

```
https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=123456, https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=234567
```

**Test Case C - Mixed**:

```
https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=123456, https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=234567
https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=345678
```

**Expected Result**: All formats accepted, same output

---

### Test 6: Configuration Test (5 minutes)

**Purpose**: Verify configuration changes work

**Steps**:

1. Edit `config.py`:
   ```python
   LOG_LEVEL = "DEBUG"
   CLEANUP_TEMP_FILES = False
   ```
2. Run system with 1 FIR
3. Check logs and temp directory

**Success Criteria**:

- [x] Debug logs appear
- [x] PDF files NOT deleted from temp_pdfs/
- [x] Excel created normally

---

### Test 7: Error Handling & Logging (5 minutes)

**Purpose**: Verify error handling

**Steps**:

1. Process FIRs normally
2. Check log file: `fir_processing.log`
3. Look for different log levels:
   - [INFO] - Normal operations
   - [WARNING] - Potential issues
   - [ERROR] - Failures

**Expected Logs**:

```
2026-05-18 12:34:56 - INFO - FIR Processing System Started
2026-05-18 12:34:57 - INFO - Starting FIR processing for 1 links
2026-05-18 12:34:58 - INFO - Playwright browser initialized
2026-05-18 12:35:00 - INFO - Downloading FIR PDFs...
2026-05-18 12:35:45 - INFO - Downloaded 1 PDFs
2026-05-18 12:35:46 - INFO - Validating FIR PDFs...
...
2026-05-18 12:36:00 - INFO - Excel report created successfully
```

---

## Performance Testing

### Benchmark Test

**Setup**: 10 FIRs from different sources

**Measurement**:

```
Start time: 12:00:00
End time: 12:08:30
Total time: 510 seconds = 8.5 minutes

Per FIR: 510/10 = 51 seconds per FIR
```

**Expected Performance**:

- Download: 30-40 seconds per FIR
- Validation: 1-2 seconds per FIR
- Extraction: 2-3 seconds per FIR
- Excel generation: 10-15 seconds total

**Benchmark Results**:

- [ ] Actual total time: **\_** seconds
- [ ] Per FIR average: **\_** seconds
- [ ] Performance acceptable: YES / NO

---

## Output Validation

### Excel File Checklist

After generation, verify:

- [ ] File exists: `output/FIR_Master_Report.xlsx`
- [ ] File size > 10 KB
- [ ] Can be opened in Excel/LibreOffice
- [ ] Header row is blue with white text
- [ ] All data rows have borders
- [ ] Columns are properly sized
- [ ] No data is cut off
- [ ] URLs in "Source Link" column are clickable
- [ ] Text in "Open FIR" cell is blue and underlined
- [ ] All 13 columns present
- [ ] Data in correct columns
- [ ] No errors or warnings in Excel

### Data Quality Checklist

- [ ] FIR Numbers format: XXXX/YYYY
- [ ] Dates format: DD/MM/YYYY
- [ ] Delay Day is numeric
- [ ] No extra whitespace in fields
- [ ] Vehicle numbers (if present) are uppercase
- [ ] Source links are functional
- [ ] PDF Names are readable

---

## Common Test Results

### Scenario: Successful Processing

```
✓ Downloaded 10 PDFs
✓ Validated 10 PDFs
✓ Extracted 10 FIR records
✓ Excel created with 10 rows
Success Rate: 100%
```

### Scenario: Some Invalid PDFs

```
✓ Downloaded 10 PDFs
⚠ Validated 8 PDFs (2 invalid)
✓ Extracted 8 FIR records
✓ Excel created with 8 rows
Success Rate: 80%
```

### Scenario: Mixed Success

```
⚠ Downloaded 10 PDFs (1 timeout, 1 not found)
✓ Validated 8 PDFs
✓ Extracted 8 FIR records
✓ Excel created with 8 rows
Success Rate: 80%
```

---

## Debugging

### Enable Debug Logging

Edit `config.py`:

```python
LOG_LEVEL = "DEBUG"
```

Then check logs for:

- Regex extraction details
- Date parsing attempts
- Vehicle number detection
- All field extractions

### Check Temp Files

```bash
# List downloaded PDFs
ls -la temp_pdfs/

# Check PDF extraction
python -c "import pdfplumber; pdf = pdfplumber.open('temp_pdfs/FIR_*.pdf'); print(pdf.pages[0].extract_text())"
```

### Verify Excel

```python
import pandas as pd
df = pd.read_excel('output/FIR_Master_Report.xlsx')
print(df)
print(df.info())
print(df.describe())
```

---

## Test Report Template

```
TEST SESSION: _____________
Date: _____________
Tester: _____________
System: _____________

TEST RESULTS:
Test 1 (Single FIR): PASS / FAIL
Test 2 (Multiple FIRs): PASS / FAIL
Test 3 (Error Handling): PASS / FAIL
Test 4 (Data Quality): PASS / FAIL
Test 5 (Input Formats): PASS / FAIL
Test 6 (Configuration): PASS / FAIL
Test 7 (Logging): PASS / FAIL

OVERALL: PASS / FAIL

NOTES:
_____________________
_____________________

ISSUES FOUND:
_____________________
_____________________

APPROVED FOR PRODUCTION: YES / NO
```

---

## Continuous Testing

### Daily Test

```bash
# Run with 1 FIR daily
python main.py < daily_test_link.txt
```

### Weekly Test

```bash
# Run with 10 FIRs weekly
python main.py < weekly_test_links.txt
```

### Monthly Test

```bash
# Run with 100 FIRs monthly
python main.py < monthly_test_links.txt
```

---

## Performance Expectations

| Scenario | Time      | Success Rate |
| -------- | --------- | ------------ |
| 1 FIR    | 40-50 sec | 95%+         |
| 5 FIRs   | 3-5 min   | 90%+         |
| 10 FIRs  | 6-10 min  | 85%+         |
| 50 FIRs  | 30-50 min | 80%+         |

---

**Note**: Times vary based on:

- Internet speed
- Portal response time
- PDF file sizes
- System resources

---

**Testing Version**: 1.0
**Last Updated**: 2026-05-18
