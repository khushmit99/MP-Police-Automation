# STABLE_BASELINE.md — Production Baseline v1

## Tag: `stable-production-v1`
**Commit:** `7fa3040`  
**Date:** 2026-06-12  
**Status:** ✅ Validated — Ready for batch processing

---

## What Is Frozen

| File | Role | Status |
|------|------|--------|
| `main.py` | Pipeline entry point, batch orchestration | 🔒 Frozen |
| `extractor.py` | Hybrid multi-stage extraction (PyMuPDF → pdfplumber → OCR) | 🔒 Frozen |
| `patterns.py` | Regex patterns, `find_ipc_sections()`, `normalize_ipc_section()` | 🔒 Frozen |
| `playwright_downloader.py` | Playwright popup/print PDF downloader | 🔒 Frozen |
| `excel_writer.py` | Excel report writer, column format, hyperlinks, delay calc | 🔒 Frozen |
| `config.py` | Paths, timeouts, column names, BNS section list | 🔒 Frozen |
| `calculations.py` | Delay day calculation, date formatting | 🔒 Frozen |
| `pdf_namer.py` | PDF filename generation | 🔒 Frozen |
| `location_mappings.py` | District/Thana alias lookups | 🔒 Frozen |

---

## Validated Behaviour

### IPC Extraction
- Supported canonical values: **`281`**, **`125(a)`**, **`106(1)`**, **`324`**
- Multiple sections joined with `", "` in document order (e.g. `281, 125(a)`)
- Bare `125` is never returned when `125(a)` is present
- Bare `106` is never returned when `106(1)` is present
- Unsupported sections (`302`, `112`, `296`, `35`, `35(g)`, `SC`, OCR noise) are silently ignored
- Debug logs emitted: `IPC candidates: [...]` and `IPC final: ...`

### Other Fields
- **FIR No:** `NNNN/YYYY` format, hybrid extraction, best-candidate selection
- **FIR Date / Accident Date:** label-based `DD/MM/YYYY` extraction
- **Vehicle Number:** Deep regex search across all pages
- **Court / Police Station / District:** Text-layer first, OCR fallback; blank if unreadable — no guessing

### Batch Isolation
- Each PDF processed in an independent `FIRDataExtractor()` instance (reset on each call)
- Per-link failures caught, logged to `logs/failed_links.csv`, batch continues
- Zero cross-row contamination guaranteed

### Known Pre-existing Limitation
Heavily CID-corrupted PDFs (`CID_COUNT > 500`) may produce empty IPC and Vehicle fields because the relevant text is stored as unmapped CID glyphs. This is a hard text-layer limitation — not a code bug.

---

## Rule for Future Changes

```
1. Create a new branch:  git checkout -b feature/<name>
2. Make changes on the branch.
3. Run validation:       python validate_production.py
4. If validation passes: merge to main, add new tag (stable-production-v2, etc.)
5. If validation fails:  git checkout main  (discard — baseline unchanged)
```

**Never overwrite this baseline without a passing validation run.**

---

## Restore Command

To restore the exact production baseline at any time:

```bash
git checkout stable-production-v1
```

Or to create a fresh branch from it:

```bash
git checkout -b hotfix/my-fix stable-production-v1
```
