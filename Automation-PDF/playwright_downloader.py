"""
Playwright-based FIR PDF downloader
Handles automated PDF download from MP Police FIR portal
"""
import asyncio
import logging
from pathlib import Path
from typing import Optional, List, Tuple
from datetime import datetime

from playwright.async_api import async_playwright, Browser, Page, BrowserContext
from config import (
    TEMP_PDFS_DIR, PLAYWRIGHT_TIMEOUT, PAGE_LOAD_TIMEOUT,
    MAX_PDF_WAIT_TIME, PDF_DOWNLOAD_DELAY
)

logger = logging.getLogger(__name__)


class FIRPDFDownloader:
    """Handles automated PDF download from FIR portal using Playwright"""
    
    def __init__(self):
        self.temp_pdfs_dir = TEMP_PDFS_DIR
        self.playwright = None
        self.browser = None
        self.temp_pdfs_dir.mkdir(exist_ok=True)
        self.startup_time = 0.0
    
    async def initialize(self):
        """Initialize Playwright browser"""
        import time
        t0 = time.time()
        try:
            self.playwright = await async_playwright().start()
            # Use chromium for better compatibility
            self.browser = await self.playwright.chromium.launch(
                headless=True,
                args=['--disable-blink-features=AutomationControlled']
            )
            logger.info("Playwright browser initialized successfully")
            self.startup_time = time.time() - t0
        except Exception as e:
            err = str(e).lower()
            if "executable doesn't exist" in err or "browser" in err and ("not found" in err or "install" in err):
                print()
                print("--------------------------------------------------")
                print("Playwright browsers are not installed.")
                print("Run one of the following:")
                print("    python -m playwright install chromium")
                print("    setup.bat  (installs everything automatically)")
                print("--------------------------------------------------")
                print()
                raise SystemExit(1) from e
            logger.error(f"Failed to initialize Playwright: {e}")
            raise
    
    async def close(self):
        """Close Playwright browser"""
        try:
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
            logger.info("Playwright browser closed")
        except Exception as e:
            logger.error(f"Error closing Playwright: {e}")
    
    async def download_fir_pdf(self, fir_link: str):
        """
        Download FIR PDF from portal link
        
        Args:
            fir_link: FIR portal URL
        
        Returns:
            Tuple of (pdf_path, pdf_filename, dict_timings) or None if failed
        """
        if not fir_link:
            logger.warning("Empty FIR link provided")
            return None
        
        context = None
        page = None
        
        try:
            import time
            # Create new context with download handling
            context = await self.browser.new_context()
            page = await context.new_page()
            
            # Set timeout
            page.set_default_timeout(PLAYWRIGHT_TIMEOUT)
            
            logger.info(f"Opening FIR link: {fir_link}")
            
            # Navigate to FIR link
            t_nav = time.time()
            await page.goto(fir_link, wait_until="domcontentloaded", timeout=PAGE_LOAD_TIMEOUT)
            nav_time = time.time() - t_nav
            logger.info(f"Navigation time: {nav_time:.2f}s")
            
            # Wait for export button or content to be visible
            t_sel = time.time()
            try:
                await page.wait_for_selector("img", state="attached", timeout=5000)
            except:
                logger.info("Report viewer image selector timed out; continuing with export attempt")
            sel_time = time.time() - t_sel
            logger.info(f"Selector wait time: {sel_time:.2f}s")
            
            logger.info("Report viewer loaded, attempting PDF download")
            
            # Start waiting for download
            t_dl = time.time()
            async with page.expect_download(timeout=MAX_PDF_WAIT_TIME) as download_info:
                try:
                    # Click Export button (usually first img or with specific selector)
                    export_buttons = await page.query_selector_all("img")
                    
                    if len(export_buttons) >= 2:
                        # Try clicking the export button
                        logger.info("Clicking export button")
                        await export_buttons[1].click()
                        await asyncio.sleep(1)  # Wait 1 second
                    
                    # Try to find and click dropdown arrow
                    if len(export_buttons) >= 3:
                        logger.info("Clicking dropdown arrow")
                        await export_buttons[2].click()
                        await asyncio.sleep(1)  # Wait 1 second
                    
                    # Try to click PDF option
                    try:
                        pdf_option = await page.query_selector("text=PDF")
                        if pdf_option:
                            logger.info("Clicking PDF option")
                            await pdf_option.click()
                        else:
                            # Try alternative selectors
                            pdf_links = await page.query_selector_all("a, button, div")
                            for link in pdf_links:
                                text = await link.text_content()
                                if text and "PDF" in text.upper():
                                    logger.info("Found and clicking PDF link")
                                    await link.click()
                                    break
                    except Exception as e:
                        logger.warning(f"Could not find PDF option: {e}")
                    
                except Exception as e:
                    logger.error(f"Error during export interaction: {e}")
                    raise
            
            # Wait for download to complete
            download = await download_info.value
            
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            pdf_filename = f"FIR_{timestamp}_{download.suggested_filename}"
            pdf_path = self.temp_pdfs_dir / pdf_filename
            
            # Save PDF
            await download.save_as(pdf_path)
            dl_time = time.time() - t_dl
            
            total_time = nav_time + sel_time + dl_time
            logger.info(f"Download time: {dl_time:.2f}s")
            logger.info(f"Total per-link time: {total_time:.2f}s")
            logger.info(f"PDF downloaded successfully: {pdf_filename}")
            
            return (str(pdf_path), pdf_filename)
            
        except asyncio.TimeoutError:
            logger.error(f"Timeout while downloading PDF from: {fir_link}")
            return None
        except Exception as e:
            logger.error(f"Error downloading PDF from {fir_link}: {e}")
            return None
        finally:
            if page:
                try:
                    await page.close()
                except:
                    pass
            if context:
                try:
                    await context.close()
                except:
                    pass
    
    async def download_multiple_pdfs(self, fir_links: List[str]) -> List[Tuple[str, str, str]]:
        """
        Download multiple FIR PDFs
        
        Args:
            fir_links: List of FIR portal URLs
        
        Returns:
            List of tuples (pdf_path, pdf_filename, original_link)
        """
        results = []
        
        for fir_link in fir_links:
            try:
                result = await self.download_fir_pdf(fir_link)
                if result:
                    pdf_path, pdf_filename = result
                    results.append((pdf_path, pdf_filename, fir_link))
                    logger.info(f"Successfully downloaded FIR from link")
                else:
                    logger.warning(f"Failed to download FIR from link")
            except Exception as e:
                logger.error(f"Exception while processing FIR link: {e}")
                continue
        
        logger.info(f"Downloaded {len(results)} out of {len(fir_links)} FIRs")
        return results


async def download_firs(fir_links: List[str]) -> List[Tuple[str, str, str]]:
    """
    Helper function to download FIRs
    
    Args:
        fir_links: List of FIR URLs
    
    Returns:
        List of downloaded PDFs with metadata
    """
    downloader = FIRPDFDownloader()
    
    try:
        await downloader.initialize()
        results = await downloader.download_multiple_pdfs(fir_links)
        return results
    finally:
        await downloader.close()
