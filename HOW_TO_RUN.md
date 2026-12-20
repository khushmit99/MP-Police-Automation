# MP Police FIR Automation — How to Run

Open **PowerShell** inside the `MP-Police-Automation` folder and copy-paste the commands below.

---

## 1. How It Works (Simple Flowchart)

```mermaid
flowchart TD
    setup["1. One-Time Setup\nsetup.bat\nPython 3.12-3.14, Automation-PDF/.venv,\npackages, Chromium & Tesseract check"]
    scrape["2. Collect FIR Links\nextracter-link/scraper.py\nOpens Chrome -> saves input/links.txt"]
    process["3. Download & Extract PDFs\nAutomation-PDF/main.py\nDownloads PDFs, runs OCR & filters BNS/IPC"]
    output["4. Final Output Ready\noutput/FIR_Master_Report.xlsx\n+ output/PDFs/ + output/logs/"]

    setup --> scrape --> process --> output
```

---

## 2. Before You Start (One-Time)

- [ ] **Windows 10 or 11** (64-bit)
- [ ] **Google Chrome** installed
- [ ] **Tesseract OCR** installed at `C:\Program Files\Tesseract-OCR` (for reading scanned PDFs)

You don't need to install Python yourself — `setup.bat` checks for Python **3.12–3.14** and installs Python 3.12 automatically if missing.

---

## 3. Step 1 — First-Time Setup (Run Once)

```
.\setup.bat
```

Wait until you see **`SETUP COMPLETE`** (safe to run again anytime — it won't erase your data).

---

## 4. Step 2 — Run Everything (One Command)

```powershell
& ".\Automation-PDF\.venv\Scripts\python.exe"        .\extracter-link\scraper.py --run-pdf
```

*(Works even if your Windows username or folder path has spaces.)*

### Optional: Run the 2 steps separately

**Collect links only:**
```powershell
& ".\Automation-PDF\.venv\Scripts\python.exe"         .\extracter-link\scraper.py
```

**Process PDFs only:**
```powershell
& ".\Automation-PDF\.venv\Scripts\python.exe"         .\Automation-PDF\main.py
```

`main.py` automatically picks **`RESUME`** if the links file hasn't changed (keeps your Excel and continues), or **`NEW RUN`** if it has (starts a fresh Excel).

---

## 5. Where Your Files Are

| Folder / File | What's Inside |
| :--- | :--- |
| `output/FIR_Master_Report.xlsx` | Final Excel report |
| `output/PDFs/` | Downloaded FIR PDFs |
| `input/links.txt` | Collected FIR links (`links_validated.txt` when using `--run-pdf`) |
| `output/logs/` | Error and run logs (`fir_processing.log`, `failed_links.csv`) |
| `progress/` | Resume data (don't delete while a run is unfinished) |

---

## 6. If Something Breaks (3 Quick Fixes)

- **Excel won't save** → Close `FIR_Master_Report.xlsx` in Excel and run again.
- **Python error** → Re-run `.\setup.bat`.
- **Stopped halfway** → Run the same command again — it picks up in **`RESUME`** mode automatically (don't delete `progress/` or `extracter-link/.chrome-profile/`).
