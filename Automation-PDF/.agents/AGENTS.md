# Automation-PDF: FIR Extraction Pipeline — Agent Rules

## Text Source Policy

- ALWAYS use the already-extracted `self.full_text` (concatenated all-page text) as the
  primary extraction source for new fields. NEVER add new PDF reads or new pdfplumber/PyMuPDF
  passes for individual field extraction.
- Use `self.page1_ocr_text` as the OCR fallback source. NEVER add new Tesseract calls
  — only reuse what the existing pipeline already computed.

## Page-Agnostic Extraction

- Do NOT hardcode page numbers when extracting fields. FIR layouts vary by district.
  Always search `self.full_text` (all pages) via regex with broad anchors.
- Point 6 (Complainant) may appear on page 1 or page 2 depending on district.
- Points 12 and 13 similarly vary. Always search the full document.

## Excel Column Placement

- New columns are ALWAYS appended after the last existing column (`dist`).
  Never insert columns in the middle of the existing order — columns A–M must remain stable
  so existing spreadsheets are not broken.

## OCR Fallback Policy

- All new fields must attempt an OCR fallback if text extraction returns empty.
  Reuse the existing `self.page1_ocr_text` (already computed by pipeline) — do not add
  new OCR passes.
- If both text + OCR fail, leave the field blank. Never write CID-corrupted text to output.

## Protected Components (DO NOT MODIFY)

The following are stable production components — do not change their logic:
- FIR No, IPC section, Court Name, Police Station, District, Vehicle Number,
  FIR Date, Accident Date extraction logic.
- OCR pipeline: Tesseract call methods (`_run_tesseract_ocr`, `_render_page1_image`,
  `_extract_locations_with_ocr`, `_extract_pages_smart`).
- Playwright downloader (`playwright_downloader.py`).
- The `_extract_label_based_fields()` core flow — only add calls at the END of this method,
  never in the middle.
- `scraper.py` in the `extracter-link` project — FIR link collection pipeline.

## Performance Constraint

- Target: ~10–11 seconds per FIR link end-to-end. Adding new field extraction must not
  increase this significantly. Zero new PDF reads = zero regression.

## New Field Convention

When adding new extracted fields:
1. Add the key with an empty-string default to `_empty_data()`.
2. Add extraction logic in `_extract_new_fields()` (or a similar new helper).
3. Call the helper at the end of `_extract_label_based_fields()` inside a try/except.
4. Add the column name to `EXCEL_COLUMNS` in `config.py` (appended after `dist`).
5. Add the row mapping in `excel_writer.py` → `add_fir_row()`.
6. Add validation print lines: `FIELDNAME: <value>` per PDF.
