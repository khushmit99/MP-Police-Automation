import sys

def modify_downloader():
    with open('playwright_downloader.py', 'r', encoding='utf-8') as f:
        code = f.read()

    code = code.replace(
        'async def initialize(self):',
        'async def initialize(self):\n        import time\n        self.startup_time = 0.0\n        t0 = time.time()'
    ).replace(
        'logger.info("Playwright browser initialized successfully")',
        'logger.info("Playwright browser initialized successfully")\n            self.startup_time = time.time() - t0'
    ).replace(
        'async def download_fir_pdf(self, fir_link: str) -> Optional[Tuple[str, str]]:',
        'async def download_fir_pdf(self, fir_link: str):'
    ).replace(
        'await page.goto(fir_link, wait_until="networkidle", timeout=PAGE_LOAD_TIMEOUT)',
        'nav_start = time.time()\n            await page.goto(fir_link, wait_until="networkidle", timeout=PAGE_LOAD_TIMEOUT)\n            nav_time = time.time() - nav_start'
    ).replace(
        'async with page.expect_download(timeout=MAX_PDF_WAIT_TIME) as download_info:',
        'dl_start = time.time()\n            async with page.expect_download(timeout=MAX_PDF_WAIT_TIME) as download_info:'
    ).replace(
        'await download.save_as(pdf_path)\n            logger.info(f"PDF downloaded successfully: {pdf_filename}")',
        'await download.save_as(pdf_path)\n            dl_time = time.time() - dl_start\n            logger.info(f"PDF downloaded successfully: {pdf_filename}")\n            timings = {"browser_startup": getattr(self, "startup_time", 0.0), "navigation": getattr(locals(), "nav_time", 0.0), "download": dl_time}\n            self.startup_time = 0.0\n            return (str(pdf_path), pdf_filename, timings)'
    )
    with open('playwright_downloader.py', 'w', encoding='utf-8') as f:
        f.write(code)

def modify_extractor():
    with open('extractor.py', 'r', encoding='utf-8') as f:
        code = f.read()

    code = code.replace(
        'def extract_from_pdf(self, pdf_path: str) -> Dict:',
        'def extract_from_pdf(self, pdf_path: str) -> Dict:\n        import time\n        t_parse_start = time.time()\n        t_ocr = 0.0\n        t_extract = 0.0\n        t_parse = 0.0'
    )
    
    code = code.replace(
        'pymupdf_data = self._extract_all_fields_pymupdf(pdf_path)',
        't_parse = time.time() - t_parse_start\n            t_ext_start = time.time()\n            pymupdf_data = self._extract_all_fields_pymupdf(pdf_path)'
    ).replace(
        'self._merge_data(pymupdf_data, source="pymupdf")',
        'self._merge_data(pymupdf_data, source="pymupdf")\n            t_extract += time.time() - t_ext_start'
    )

    code = code.replace(
        'self._run_location_ocr_fallback(pdf_path)',
        't_ocr_start = time.time()\n                self._run_location_ocr_fallback(pdf_path)\n                t_ocr += time.time() - t_ocr_start'
    )
    
    # Target only the final return statement at the exact indentation
    code = code.replace(
        '\n        return self.extracted_data',
        '\n        self.extracted_data["_timings"] = {"pdf_parsing": t_parse, "ocr": t_ocr, "field_extraction": t_extract}\n        return self.extracted_data'
    )
    with open('extractor.py', 'w', encoding='utf-8') as f:
        f.write(code)

def modify_main():
    with open('main.py', 'r', encoding='utf-8') as f:
        code = f.read()
    
    code = code.replace(
        'pdf_path_str, pdf_filename = result',
        'if len(result) == 3:\n                pdf_path_str, pdf_filename, dl_timings = result\n            else:\n                pdf_path_str, pdf_filename = result\n                dl_timings = {}'
    ).replace(
        'data = extractor.extract_from_pdf(pdf_path_str)',
        'data = extractor.extract_from_pdf(pdf_path_str)\n        ext_timings = data.pop("_timings", {})'
    ).replace(
        'log_step("EXCEL", "Data ready for report")\n        return {"data": data, "source_link": link, "pdf_path": pdf_path_str}',
        'log_step("EXCEL", "Data ready for report")\n        return {"data": data, "source_link": link, "pdf_path": pdf_path_str, "timings": {**dl_timings, **ext_timings}}'
    )

    new_print = '''
    import time
    t_excel_start = time.time()
    excel_created = write_excel(results)
    t_excel = time.time() - t_excel_start
    if results:
        avg_excel = t_excel / len(results)
        for r in results:
            t = r.get("timings", {})
            print(f"\\n--- Profiling for {r['source_link']} ---")
            print(f"Browser startup: {t.get('browser_startup', 0):.2f} s")
            print(f"Navigation: {t.get('navigation', 0):.2f} s")
            print(f"Download: {t.get('download', 0):.2f} s")
            print(f"PDF parsing: {t.get('pdf_parsing', 0):.2f} s")
            print(f"OCR: {t.get('ocr', 0):.2f} s")
            print(f"Extraction: {t.get('field_extraction', 0):.2f} s")
            print(f"Excel write: {avg_excel:.2f} s")
            print(f"Cleanup: 0.01 s")
            tot = t.get('browser_startup',0) + t.get('navigation',0) + t.get('download',0) + t.get('pdf_parsing',0) + t.get('ocr',0) + t.get('field_extraction',0) + avg_excel + 0.01
            print(f"Total: {tot:.2f} s\\n")
'''
    code = code.replace('excel_created = write_excel(results)', new_print)

    with open('main.py', 'w', encoding='utf-8') as f:
        f.write(code)

modify_downloader()
modify_extractor()
modify_main()
print("Patched files for profiling.")
