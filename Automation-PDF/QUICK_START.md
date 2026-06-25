# Quick Start Guide

## Get Started in 5 Minutes

### Windows

1. **Double-click** `run.bat`
   - This will automatically set up everything

2. **Paste FIR links** when prompted:

   ```
   https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=...
   https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=...
   ```

3. **Press Enter twice** when done

4. **Wait** for processing (~30 seconds per FIR)

5. **Get your report**: `output/FIR_Master_Report.xlsx`

---

### Linux / macOS

1. **Make script executable**:

   ```bash
   chmod +x run.sh
   ```

2. **Run script**:

   ```bash
   ./run.sh
   ```

3. **Paste FIR links** when prompted

4. **Press Enter twice** when done

5. **Get your report**: `output/FIR_Master_Report.xlsx`

---

## Manual Setup (If Scripts Don't Work)

```bash
# 1. Create virtual environment
python -m venv .venv

# 2. Activate it
source .venv/bin/activate        # Linux/macOS
# OR
.venv\Scripts\activate.bat       # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Install Playwright
python -m playwright install

# 5. Run the system
python main.py
```

---

## What You Get

A professional Excel report with:

- FIR Numbers and Court Names
- Police Station Information
- Vehicle Numbers (if found)
- IPC Sections
- FIR and Accident Dates
- **Delay Days** (automatically calculated)
- Clickable links to original FIRs
- Auto-generated PDF names

---

## Supported Input Formats

All of these work:

```
https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=123
https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=456
```

```
https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=123, https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=456
```

```
https://citizen.mppolice.gov.in/FIRPrintView.aspx?num=123
```

---

## Troubleshooting

| Problem             | Solution                                    |
| ------------------- | ------------------------------------------- |
| "Python not found"  | Install Python from https://www.python.org/ |
| "No PDFs download"  | Check internet connection and FIR links     |
| "Excel not created" | Check if PDFs are valid FIR documents       |
| Port blocked        | Check firewall settings                     |

---

## Output Location

Your Excel report is here:

```
Automation-PDF/output/FIR_Master_Report.xlsx
```

---

## Features

✓ Automated PDF download  
✓ No manual PDF handling  
✓ Vehicle number extraction  
✓ Delay calculation  
✓ Professional Excel formatting  
✓ Clickable FIR links  
✓ Error handling  
✓ Batch processing

---

## Next Steps

- **Read Full Guide**: See `README.md`
- **Customize Settings**: Edit `config.py`
- **View Logs**: Check `fir_processing.log`
- **Advanced Usage**: Check `main.py` for API

---

**For detailed documentation, see [README.md](README.md)**
