# Configuration Examples

## Default Configuration

The default `config.py` includes:

- Playwright timeout: 60 seconds
- PDF download timeout: 30 seconds
- Page load timeout: 45 seconds
- Auto cleanup of temp files: Enabled
- Batch processing: 5 concurrent operations

## Common Customizations

### Slower Network Connection

```python
# config.py

# Increase timeouts
PLAYWRIGHT_TIMEOUT = 120000  # 120 seconds
PAGE_LOAD_TIMEOUT = 90000    # 90 seconds
MAX_PDF_WAIT_TIME = 60000    # 60 seconds
PDF_DOWNLOAD_DELAY = 5000    # 5 seconds

# Reduce concurrent batch size
BATCH_SIZE = 2
```

### Fast Network Connection

```python
# config.py

# Reduce timeouts
PLAYWRIGHT_TIMEOUT = 30000   # 30 seconds
PAGE_LOAD_TIMEOUT = 20000    # 20 seconds
MAX_PDF_WAIT_TIME = 15000    # 15 seconds

# Increase batch size for faster processing
BATCH_SIZE = 10
```

### Keep Temporary PDFs

```python
# config.py

# Don't delete temp PDFs after processing
CLEANUP_TEMP_FILES = False
```

### Enable Debug Logging

```python
# config.py

LOG_LEVEL = "DEBUG"  # Instead of "INFO"
```

### Custom Output Directory

```python
# config.py

from pathlib import Path

# Custom output location
OUTPUT_DIR = Path("C:/Reports/FIR_Reports")
EXCEL_OUTPUT_FILE = OUTPUT_DIR / "FIR_Master_Report.xlsx"
```

### Modify Required Keywords

```python
# config.py

# More strict validation
REQUIRED_KEYWORDS = [
    "FIR",
    "Police Station",
    "thana",
    "Date",
    "Section",
    "IPC",
    "accused",
]

# Less strict validation
REQUIRED_KEYWORDS = [
    "FIR",
    "Police",
]
```

## Environment Variables

Create a `.env` file for sensitive settings:

```env
# .env

FIR_PORTAL_URL=https://citizen.mppolice.gov.in/FIRPrintView.aspx
PLAYWRIGHT_HEADLESS=true
LOG_LEVEL=INFO
CLEANUP_TEMP_FILES=true
```

Then load in `config.py`:

```python
from dotenv import load_dotenv
import os

load_dotenv()

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
CLEANUP_TEMP_FILES = os.getenv("CLEANUP_TEMP_FILES", "true").lower() == "true"
```

## API Configuration

For programmatic usage:

```python
from config import TEMP_PDFS_DIR, OUTPUT_DIR, EXCEL_COLUMNS
from pathlib import Path

# Override paths
custom_temp = Path("./my_temp_pdfs")
custom_output = Path("./my_output")

# Use in your code
pdf_path = custom_temp / "fir_pdf.pdf"
```

## Production Deployment

For production:

```python
# config.py

import logging

# Security & Performance
PLAYWRIGHT_TIMEOUT = 120000
PAGE_LOAD_TIMEOUT = 60000
BATCH_SIZE = 5

# Logging
LOG_LEVEL = "WARNING"  # Less verbose
LOG_FILE = Path("/var/log/fir_system/fir_processing.log")

# Cleanup
CLEANUP_TEMP_FILES = True

# Validation
REQUIRED_KEYWORDS = [
    "FIR",
    "Police",
    "thana",
]

# Export settings
EXCEL_OUTPUT_FILE = Path("/data/reports/FIR_Master_Report.xlsx")
```

## Testing Configuration

For testing:

```python
# config_test.py

from config import *

# Fast timeouts for testing
PLAYWRIGHT_TIMEOUT = 15000
PAGE_LOAD_TIMEOUT = 10000
MAX_PDF_WAIT_TIME = 5000

# Small batch size
BATCH_SIZE = 1

# Use test directory
TEMP_PDFS_DIR = Path("./test_temp_pdfs")
OUTPUT_DIR = Path("./test_output")

# Less strict validation for testing
REQUIRED_KEYWORDS = ["FIR", "Police"]
```

## Performance Tuning

### For Large Batches

```python
# config.py

BATCH_SIZE = 10
PLAYWRIGHT_TIMEOUT = 90000
PDF_DOWNLOAD_DELAY = 1000

# Optional: Use pyppeteer instead of chromium
# from playwright.async_api import async_playwright
# browser = await playwright.firefox.launch()  # Lighter than chromium
```

### Memory Optimization

```python
# config.py

# Process one at a time to save memory
BATCH_SIZE = 1

# Delete PDFs immediately after processing
CLEANUP_TEMP_FILES = True

# Limit log file size
LOG_LEVEL = "WARNING"
```

---

**Note**: Always test configuration changes with a small set of FIR links before running on large batches.
