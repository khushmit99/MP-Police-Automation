"""
MP Police FIR Scraper - Playwright Python

District-driven workflow:
1. Open homepage and wait for manual OTP login confirmation.
2. Open FIR search.
3. Ask the user to select one district.
4. Load every police station for that district.
5. Ask for a date range and scrape with progress resume.
"""
from typing import Any, Callable, Tuple
import argparse
import atexit
import json
import logging
import re
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Set

from playwright.sync_api import Browser, BrowserContext, Page, TimeoutError, sync_playwright

from browser_launcher import (
    CHROME_PROFILE_DIR,
    ProfileLockedError,
    close_context_gracefully,
    find_chrome_executable,
    launch_chrome_profile_context,
    verify_cookies,
)

import sys
_REPO_DIR = Path(__file__).resolve().parent.parent
if str(_REPO_DIR) not in sys.path:
    sys.path.insert(0, str(_REPO_DIR))

from paths import LINKS_FILE, VALIDATED_LINKS_FILE, LOG_DIR, PROGRESS_DIR, PROJECT_ROOT, PDF_DIR

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SelectOption:
    label: str
    value: str

PIPELINE_START_TIME = datetime.now()
PIPELINE_MODE = "scraper"
PIPELINE_STATUS = "FAILED"
GLOBAL_SCRAPER = None

def generate_run_summary():
    end_time = datetime.now()
    duration_seconds = (end_time - PIPELINE_START_TIME).total_seconds()
    
    logs_dir = LOG_DIR
    logs_dir.mkdir(parents=True, exist_ok=True)
    summary_file = logs_dir / "run_summary.json"
    
    summary = {
        "pipeline_version": "1.0.0",
        "start_time": PIPELINE_START_TIME.isoformat(timespec='seconds'),
        "end_time": end_time.isoformat(timespec='seconds'),
        "duration_seconds": round(duration_seconds, 2),
        "mode": PIPELINE_MODE,
        "total_processed_urls": GLOBAL_SCRAPER.total_saved_this_run if GLOBAL_SCRAPER else 0,
        "successful_urls": 0,
        "failed_urls": 0,
        "success_rate_percent": 0.0,
        "failure_rate_percent": 0.0,
        "excel_output_path": None,
        "failed_links_output_path": None,
        "failure_summary_output_path": None,
        "status": PIPELINE_STATUS
    }
    
    # pdf_run_stats.json is written by Automation-PDF/main.py into LOG_DIR
    pdf_stats_file = LOG_DIR / "pdf_run_stats.json"
    if PIPELINE_MODE == "run-pdf" and pdf_stats_file.exists():
        try:
            with open(pdf_stats_file, "r") as f:
                pdf_stats = json.load(f)
            summary.update(pdf_stats)
        except Exception:
            pass
            
    temp_file = summary_file.with_name("run_summary.json.tmp")
    with open(temp_file, "w") as f:
        json.dump(summary, f, indent=4)
    temp_file.replace(summary_file)

atexit.register(generate_run_summary)


class FIRScraper:
    """Scraper for MP Police FIR website."""

    BASE_URL = "https://citizen.mppolice.gov.in"
    FIR_SEARCH_PATH = "/FirSearch.aspx"
    LINKS_FILE = str(LINKS_FILE)
    VALIDATED_LINKS_FILE = str(VALIDATED_LINKS_FILE)
    PROGRESS_FILE = str(PROGRESS_DIR / "scraper_progress.json")

    def __init__(
        self,
        headless: bool = False,
        *,
        use_existing_profile: bool = False,
        chrome_user_data_dir: Optional[Path] = None,
        chrome_profile_name: str = "Default",
    ):
        self.headless = headless
        self.use_existing_profile = use_existing_profile
        self.chrome_user_data_dir = chrome_user_data_dir
        self.chrome_profile_name = chrome_profile_name
        self.seen_urls: Set[str] = set()
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self._links_handle = None
        self.completed_keys: Set[str] = set()
        self.progress: Dict = {}
        self.urls_saved_this_search = 0
        self.total_saved_this_run = 0
        self.is_resume_run = False
        # Proven click strategy discovered by _verify_fir_rows().
        # None until verification runs; set to a dict once a click succeeds.
        self._fir_click_strategy: Optional[Dict] = None
        # Frame in which FIR numbers were found (None = main page).
        self._fir_frame = None

    def _load_existing_links(self) -> Set[str]:
        links_path = Path(self.LINKS_FILE)
        if not links_path.exists():
            return set()
        with links_path.open("r", encoding="utf-8") as handle:
            return {line.strip() for line in handle if line.strip()}

    def _load_links_after_login(self) -> None:
        self.seen_urls = self._load_existing_links()

    def _save_url(self, url: str) -> bool:
        if not url or url in self.seen_urls:
            return False

        try:
            if self._links_handle is None:
                self._links_handle = Path(self.LINKS_FILE).open("a", encoding="utf-8")

            self._links_handle.write(url + "\n")
            self._links_handle.flush()
            import os
            os.fsync(self._links_handle.fileno())
        except Exception as e:
            logger.error("Failed to write URL to links.txt: %s", e)
            return False

        self.seen_urls.add(url)
        self.urls_saved_this_search += 1
        self.total_saved_this_run += 1
        print(f"\nURL Saved:\n{url}\nTotal URLs Saved: {len(self.seen_urls)}\n")
        return True

    def _start_browser(self, playwright) -> None:
        if self.headless:
            logger.warning("Headless mode is disabled for OTP reliability; launching visible Chrome.")

        self.context = launch_chrome_profile_context(
            playwright,
            profile_dir=CHROME_PROFILE_DIR,
            use_existing_profile=self.use_existing_profile,
            chrome_user_data_dir=self.chrome_user_data_dir,
            chrome_profile_name=self.chrome_profile_name,
            logger=logger,
        )
        self.browser = self.context.browser

        self.page = self.context.pages[0] if self.context.pages else self.context.new_page()

    def stop_browser(self) -> None:
        if self._links_handle:
            self._links_handle.close()
            self._links_handle = None
        if self.context:
            logger.info("Closing persistent Chrome session...")
            close_context_gracefully(self.context, logger)
            self.context = None
            self.browser = None

    @property
    def fir_search_url(self) -> str:
        return f"{self.BASE_URL}{self.FIR_SEARCH_PATH}"

    def _wait_for_load(self, timeout: int = 10000) -> None:
        try:
            self.page.wait_for_load_state("domcontentloaded", timeout=timeout)
        except TimeoutError:
            pass

    def _safe_visible(self, element) -> bool:
        try:
            return bool(element and element.is_visible())
        except Exception:
            return False

    def _body_text(self) -> str:
        try:
            body = self.page.query_selector("body")
            return (body.evaluate("element => element.innerText") or "") if body else ""
        except Exception:
            return ""

    def _wait_for_body_change(self, previous_text: str, timeout: int = 10000) -> None:
        if not previous_text:
            return
        try:
            self.page.wait_for_function(
                "previous => document.body && document.body.innerText !== previous",
                arg=previous_text,
                timeout=timeout,
            )
        except TimeoutError:
            logger.info("Search results did not visibly change before timeout; continuing.")

    def login_with_otp(self) -> bool:
        logger.info("=" * 70)
        logger.info("MANUAL OTP LOGIN REQUIRED")
        logger.info("=" * 70)

        def handle_dialog(dialog):
            try:
                dialog_type = dialog.type
                dialog.dismiss()
                logger.info("[DIALOG]\nType: %s\nAction: dismissed", dialog_type)
            except Exception:
                logger.debug("[DIALOG]\nNo active dialog. Ignoring.")
                
        self.page.on("dialog", handle_dialog)

        try:
            logger.info("Opening portal homepage...")
            self.page.goto("https://citizen.mppolice.gov.in/")
            print("\nEnter mobile number and request OTP.")
            input("Press ENTER in the terminal after login is complete.")

            try:
                if self.page.is_closed():
                    logger.warning("Verification warning: Page is closed.")
                else:
                    current_url = self.page.url
                    if self.FIR_SEARCH_PATH.lower() in current_url.lower():
                        logger.info("Already on FIR search page.")
                    else:
                        logger.info("Waiting up to 10 seconds for page load...")
                        try:
                            self.page.wait_for_load_state("networkidle", timeout=10000)
                        except Exception as wait_exc:
                            logger.warning("Wait for networkidle timed out or failed: %s", wait_exc)
            except Exception as exc:
                logger.warning("Verification failed: %s", exc)

            cookie_count = verify_cookies(self.context, logger)
            if cookie_count == 0:
                logger.warning(
                    "No cookies detected after login. "
                    "If you see the portal dashboard, login may still be valid – proceeding."
                )
            else:
                logger.info("Session confirmed: %s cookie(s) will be persisted to profile.", cookie_count)
            return True
        except Exception as exc:
            logger.error("Login error: %s", exc)
            return False
        finally:
            try:
                self.page.remove_listener("dialog", handle_dialog)
            except Exception as e:
                logger.debug("Failed to remove dialog listener: %s", e)

    def navigate_to_fir_search(self, timeout: int = 30000) -> bool:
        try:
            if self._is_fir_search_form_ready(timeout=1000, log_missing=False):
                return True

            logger.info("Opening FIR search page: %s", self.fir_search_url)
            self.page.goto(self.fir_search_url, wait_until="domcontentloaded", timeout=timeout)
            return self._is_fir_search_form_ready(timeout=timeout)
        except Exception as exc:
            logger.error("Navigation error: %s", exc)
            return False

    def _find_select(self, keywords: List[str], fallback_index: int = 0):
        selects = [select for select in self.page.query_selector_all("select") if self._safe_visible(select)]
        if not selects:
            return None

        lowered_keywords = tuple(keyword.lower() for keyword in keywords)
        for select in selects:
            attrs = " ".join(
                filter(
                    None,
                    [
                        select.get_attribute("name"),
                        select.get_attribute("id"),
                        select.get_attribute("formcontrolname"),
                        select.get_attribute("aria-label"),
                    ],
                )
            ).lower()
            if any(keyword in attrs for keyword in lowered_keywords):
                return select

        if len(selects) > fallback_index:
            return selects[fallback_index]
        return None

    def _select_options(self, select) -> List[SelectOption]:
        options: List[SelectOption] = []
        # English and Hindi placeholder texts to skip
        placeholders = {
            "",
            "select",
            "select district",
            "select police station",
            "police station",
            "district",
            "--select--",
            "-- select --",
            "all",
            # Hindi placeholders
            "चयन करें",
            "जिला चुनें",
            "थाना चुनें",
            "थाना",
            "जिला",
        }

        for option in select.query_selector_all("option"):
            label = (option.text_content() or "").strip()
            value = (option.get_attribute("value") or "").strip()
            # Skip disabled options
            if option.get_attribute("disabled") is not None:
                continue
            # Skip empty values like "0" or "-1" which are common placeholder values
            if value in ("", "0", "-1", "null", "undefined"):
                continue
            if label in placeholders or not (label or value):
                continue
            options.append(SelectOption(label=label or value, value=value or label))

        return options

    def get_districts(self) -> List[SelectOption]:
        district_select = self._find_select(["district", "dist"], fallback_index=0)
        if not district_select:
            return []
        options = self._select_options(district_select)
        logger.info("[SELECT] District options loaded: %s", len(options))
        return options

    def prompt_for_districts(self, default_district: str = "") -> Tuple[List[Tuple[int, SelectOption]], List[str]]:
        districts = self.get_districts()
        if not districts:
            raise RuntimeError("No districts found in dropdown.")

        print("\nAvailable districts:")
        for index, district in enumerate(districts, 1):
            print(f"{index}. {district.label}")

        all_index = len(districts) + 1
        print(f"{all_index}. ALL DISTRICTS")

        while True:
            prompt = f"Select district by number, name, or choose {all_index} for ALL DISTRICTS"
            if default_district:
                prompt += f" [{default_district}]"
            choice_str = input(f"{prompt}: ").strip()
            if not choice_str and default_district:
                choice_str = default_district

            if not choice_str:
                print("Input is blank. Please enter at least one district.")
                continue

            if choice_str.upper() == "ALL" or choice_str == str(all_index):
                selected = [(i, d) for i, d in enumerate(districts, 1)]
                return selected, []

            # Check if it is a single district name
            if "," not in choice_str and " " not in choice_str and not choice_str.isdigit():
                normalized = choice_str.casefold()
                found_district = None
                found_idx = None
                for idx, district in enumerate(districts, 1):
                    if normalized in {district.label.casefold(), district.value.casefold()}:
                        found_district = district
                        found_idx = idx
                        break
                if found_district:
                    return [(found_idx, found_district)], []

            # Parse comma or space separated district numbers
            if "," in choice_str:
                parts = [p.strip() for p in choice_str.split(",") if p.strip()]
            else:
                parts = [p.strip() for p in choice_str.split(" ") if p.strip()]

            if not parts:
                print("Input is blank. Please enter at least one district.")
                continue

            selected = []
            warnings = []
            seen_nums = set()

            for part in parts:
                if not part.isdigit():
                    warnings.append(f'"{part}" is invalid.')
                    continue
                num = int(part)
                if num in seen_nums:
                    warnings.append(f"Duplicate district {num} ignored.")
                    continue
                if not (1 <= num <= len(districts)):
                    warnings.append(f"District {num} does not exist.")
                    continue
                
                seen_nums.add(num)
                selected.append((num, districts[num - 1]))

            if not selected:
                print("\nWarnings:")
                for w in warnings:
                    print(w)
                print("No valid districts selected. Please try again.")
                continue

            return selected, warnings

    def _load_progress(self) -> None:
        progress_path = Path(self.PROGRESS_FILE)
        if progress_path.exists():
            try:
                with progress_path.open("r", encoding="utf-8") as handle:
                    data = json.load(handle)
                    self.progress = data
                    self.completed_keys = set(data.get("completed_keys", []))
                    self.is_resume_run = len(self.completed_keys) > 0
                    logger.info("Loaded progress from %s. Resuming scrape.", self.PROGRESS_FILE)
            except Exception as e:
                logger.warning("Failed to load progress file: %s. Starting fresh.", e)
                self.progress = {}
                self.completed_keys = set()
                self.is_resume_run = False
        else:
            self.progress = {}
            self.completed_keys = set()
            self.is_resume_run = False

    def _save_progress(self) -> None:
        try:
            progress_path = Path(self.PROGRESS_FILE)
            self.progress["completed_keys"] = list(self.completed_keys)
            self.progress["urls_saved"] = len(self.seen_urls)
            self.progress["updated_at"] = datetime.now().isoformat(timespec="seconds")
            with progress_path.open("w", encoding="utf-8") as handle:
                json.dump(self.progress, handle, indent=2)
        except Exception as e:
            logger.error("Failed to save progress: %s", e)

    def _mark_date_done(self, key: str) -> None:
        self.completed_keys.add(key)
        self.progress["urls_saved"] = len(self.seen_urls)
        self.progress["updated_at"] = datetime.now().isoformat(timespec="seconds")
        self._save_progress()

    def prompt_for_district(self, default_district: str = ""):
        districts = self.get_districts()
        if not districts:
            raise RuntimeError("No districts found in dropdown.")

        print("\nAvailable districts:")
        for index, district in enumerate(districts, 1):
            print(f"{index}. {district.label}")

        all_index = len(districts) + 1
        print(f"{all_index}. 🌐 ALL DISTRICTS")

        while True:
            prompt = f"Select district by number, name, or choose {all_index} for ALL DISTRICTS"
            if default_district:
                prompt += f" [{default_district}]"
            choice = input(f"{prompt}: ").strip()
            if not choice and default_district:
                choice = default_district

            if choice.upper() == "ALL":
                return "ALL"

            if choice.isdigit():
                index = int(choice)
                if index == all_index:
                    return "ALL"
                if 1 <= index <= len(districts):
                    return districts[index - 1]

            normalized = choice.casefold()
            for district in districts:
                if normalized in {district.label.casefold(), district.value.casefold()}:
                    return district
            print("Invalid district selection. Please try again.")

    def select_district(self, district: SelectOption) -> bool:
        """Select a district in the dropdown. Returns True on success."""
        for attempt in range(3):
            district_select = self._find_select(["district", "dist"], fallback_index=0)
            if not district_select:
                logger.info("District dropdown not found. Navigating back to FirSearch.aspx...")
                if self.navigate_to_fir_search():
                    self._wait_for_load()
                    logger.info("[SELECT] Reacquired dropdown after DOM refresh.")
                    district_select = self._find_select(["district", "dist"], fallback_index=0)

            if not district_select:
                if attempt == 2:
                    logger.error("District dropdown not found after %d attempts.", attempt + 1)
                    return False
                time.sleep(0.5)
                continue

            try:
                district_select.wait_for_element_state("visible", timeout=5000)
                try:
                    district_select.select_option(value=district.value, timeout=5000)
                except Exception:
                    district_select.select_option(label=district.label, timeout=5000)

                logger.info("[DISTRICT] Selected: %s (attempt %d)", district.label, attempt + 1)
                self._wait_for_load()
                return True
            except Exception as exc:
                logger.info("Select district attempt %d failed: %s", attempt + 1, exc)
                if attempt == 2:
                    logger.error("Could not select district '%s' after 3 attempts: %s", district.label, exc)
                    return False
                time.sleep(0.5)
        return False

    def _station_select(self):
        return self._find_select(["station", "police", "ps", "thana"], fallback_index=1)

    def get_station_options(self) -> List[SelectOption]:
        station_select = self._station_select()
        if not station_select:
            return []
        return self._select_options(station_select)

    def _find_date_input(self):
        selectors = [
            "input[type='date']",
            "input[placeholder*='date' i]",
            "input[name*='date' i]",
            "input[id*='date' i]",
            "input[aria-label*='date' i]",
        ]
        for selector in selectors:
            for date_input in self.page.query_selector_all(selector):
                if self._safe_visible(date_input):
                    return date_input
        return None

    def _find_search_button(self):
        for button in self.page.query_selector_all("button, input[type='submit'], input[type='button']"):
            if not self._safe_visible(button):
                continue

            text = (button.text_content() or button.get_attribute("value") or "").strip().lower()
            attrs = " ".join(
                filter(
                    None,
                    [
                        text,
                        button.get_attribute("name"),
                        button.get_attribute("id"),
                        button.get_attribute("aria-label"),
                    ],
                )
            ).lower()
            if any(term in attrs for term in ("search", "submit", "खोज")):
                return button

        return None

    def _is_fir_search_form_ready(self, timeout: int = 30000, log_missing: bool = True) -> bool:
        deadline = time.time() + (timeout / 1000)

        while time.time() < deadline:
            district_select = self._find_select(["district", "dist"], fallback_index=0)
            station_select = self._station_select()
            date_input = self._find_date_input()
            search_button = self._find_search_button()

            if all(
                self._safe_visible(element)
                for element in (district_select, station_select, date_input, search_button)
            ):
                logger.info("FIR search form detected.")
                return True

            time.sleep(0.25)

        if log_missing:
            logger.error("FIR search form not detected. Required: district, police station, date, search button.")
        return False

    def load_police_stations(self, previous_first_five: List[str] = None, district_label: str = "Unknown"):
        """Wait for the police station dropdown to be fully populated, then return all stations.

        Uses a stability check: waits until the option count is non-zero and unchanged
        across two consecutive polls 100 ms apart, to avoid reading a partially-loaded list.
        """
        deadline = time.time() + 30
        logger.info("Waiting for police stations to load...")
        previous_count = -1
        warned = False
        while time.time() < deadline:
            station_select = self._station_select()
            if station_select:
                options = self._select_options(station_select)
                count = len(options)
                if count > 0 and count == previous_count:
                    # Count is stable — dropdown is fully populated
                    first_five = [opt.label for opt in options[:5]]
                    if previous_first_five and first_five == previous_first_five:
                        if not warned:
                            logger.warning("[WARN] First 5 stations match previous district. Continuing to wait...")
                            warned = True
                        previous_count = -1
                        time.sleep(0.1)
                        continue

                    logger.info("[SELECT] Station options loaded: %s", count)
                    logger.info("[DISTRICT] Police stations loaded: %s", count)
                    print(f"First 5 stations loaded: {first_five}")
                    return options
                previous_count = count
            time.sleep(0.1)
            
        logger.error("[ERROR] Police stations failed to load for district: %s", district_label)
        logger.error("[ERROR] Skipping district and continuing...")
        return []

    def select_police_station(self, station: SelectOption) -> bool:
        """Select a police station. Retries up to 3 times on stale element or timeout."""
        for attempt in range(3):
            station_select = self._station_select()
            if not station_select:
                logger.info("Police station dropdown not found (attempt %d).", attempt + 1)
                if attempt == 2:
                    logger.error("Police station dropdown not found after 3 attempts.")
                    return False
                time.sleep(0.5)
                continue

            try:
                station_select.wait_for_element_state("visible", timeout=5000)
                try:
                    station_select.select_option(value=station.value, timeout=5000)
                except Exception:
                    station_select.select_option(label=station.label, timeout=5000)

                self._wait_for_load()
                return True
            except Exception as exc:
                logger.info("Select station attempt %d failed: %s", attempt + 1, exc)
                if attempt == 2:
                    logger.error("Could not select police station '%s' after 3 attempts: %s", station.label, exc)
                    return False
                time.sleep(0.5)
        return False

    def prompt_for_dates(self, default_start: str = "", default_end: str = "") -> tuple[str, str]:
        while True:
            start_date = input(f"Start Date YYYY-MM-DD [{default_start}]: ").strip() or default_start
            end_date = input(f"End Date YYYY-MM-DD [{default_end}]: ").strip() or default_end
            try:
                start = datetime.strptime(start_date, "%Y-%m-%d")
                end = datetime.strptime(end_date, "%Y-%m-%d")
            except ValueError:
                print("Invalid date format. Use YYYY-MM-DD.")
                continue
            if start.__gt__(end):
                print("Start Date cannot be after End Date.")
                continue
            if start.__lt__(datetime(1900, 1, 1)) or end.__gt__(datetime.now()):
                print("Dates must be between 01/01/1900 and today.")
                continue
            return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")

    def _date_strings(self, start_date: str, end_date: str) -> List[str]:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        total_days = (end - start).days + 1
        return [(start + timedelta(days=offset)).strftime("%Y-%m-%d") for offset in range(total_days)]

    def _fill_date_fields(self, search_date: str) -> None:
        from datetime import datetime
        dt = datetime.strptime(search_date, "%Y-%m-%d")
        if not (dt.__ge__(datetime(1900, 1, 1)) and dt.__le__(datetime.now())):
            raise ValueError(f"Invalid date out of bounds: {search_date}")
        display_date = dt.strftime("%d/%m/%Y")
        date_input = self._find_date_input()
        if not date_input:
            raise RuntimeError("Date field not found.")

        logger.info("[DATE] Intended value: %s", display_date)

        # 1. Clear the date field completely
        date_input.focus()
        date_input.press("Control+A")
        date_input.press("Backspace")
        date_input.evaluate("el => el.value = ''")
        time.sleep(0.1)

        # 2. Fill exactly DD/MM/YYYY
        date_input.fill(display_date)
        
        # 3. Read the value back with input.value.trim()
        actual = (date_input.evaluate("el => el.value") or "").strip()
        logger.info("[DATE] Actual field value: %s", actual)

        # 4. If it is not exactly DD/MM/YYYY, raise an error and DO NOT click Search.
        if actual != display_date:
            raise ValueError(f"[DATE] Field value mismatch: intended={display_date!r} actual={actual!r}")

    def _click_search(self) -> bool:
        """Click Search and wait for the page to show either a results table
        or a validation error message.  Logs the full error text if one appears
        and raises ValueError so the caller skips extraction.
        """
        button = self._find_search_button()
        if not button:
            logger.warning("Search button not found.")
            return False

        button.click()
        self._wait_for_load()

        # Poll for up to 8 s for either a <tr> (results) or known error text.
        POLL_INTERVAL = 0.5
        POLL_MAX = 8.0
        polls = int(POLL_MAX / POLL_INTERVAL)
        error_phrases = (
            "invalid date", "date must be", "enter valid date",
            "date format", "01/01/1900",
        )

        for _ in range(polls):
            body = self._body_text()
            body_lower = body.lower()

            # Check for validation error first
            for phrase in error_phrases:
                if phrase in body_lower:
                    # Capture the full visible error text for logging
                    error_text = body.strip()[:400]
                    logger.error(
                        "[ERROR] Search rejected — validation message on page:\n%s",
                        error_text,
                    )
                    raise ValueError("Date validation error shown on page.")

            # Check for results table on main page or any frame
            for ctx in [self.page, *self.page.frames]:
                try:
                    if ctx.query_selector("tr"):
                        logger.info("[SEARCH] Results table detected — proceeding.")
                        return True
                except Exception:
                    continue

            time.sleep(POLL_INTERVAL)

        # Timeout — no table and no error found; let _has_results_table() decide
        logger.warning("[SEARCH] Timed out waiting for results table or error message.")
        return True

    def _has_results_table(self) -> bool:
        """Return True only when the page shows actual search results.

        Returns False (and logs the reason) when:
        - the Hindi date-validation message is visible, OR
        - no table rows are present in the page/frames.
        """
        body = self._body_text()

        # The portal shows this string (with the invariant date part) when the
        # entered date is outside the allowed range.
        if "01/01/1900" in body:
            logger.error("[ERROR] Search rejected due to invalid date (portal validation message found).")
            return False

        # Check main page and all frames for <tr> rows that are NOT inside the
        # search form itself.  We count rows in any frame/page context; if the
        # only rows belong to the search form we'd have passed them even on the
        # error page, so we require at least 2 rows (header + 1 data row).
        for ctx in [self.page, *self.page.frames]:
            try:
                rows = ctx.query_selector_all("tr")
                if len(rows) >= 2:
                    return True
            except Exception:
                continue

        logger.info("[VERIFY] No results table found after search — skipping FIR detection.")
        return False

    def _count_fir_links(self) -> int:
        """Count how many rows have an <a> in the 2nd column using the same logic as extraction."""
        import re
        fir_re = re.compile(r"\b\d{3,6}/\d{4}\b")
        for ctx in [self.page, *self.page.frames]:
            try:
                rows = ctx.query_selector_all("tr")
                if len(rows) < 2:
                    continue
                count = 0
                for row_idx, row in enumerate(rows):
                    if row_idx == 0:
                        continue
                    cells = row.query_selector_all("td")
                    if len(cells) >= 2:
                        fir_text = (cells[1].inner_text() or "").strip()
                        if fir_re.search(fir_text) and cells[1].query_selector("a"):
                            count += 1
                if count > 0:
                    return count
            except Exception:
                continue
        return 0

    def search_firs_by_date(self, search_date: str) -> List[str]:
        try:
            if not self._is_fir_search_form_ready(timeout=5000):
                return []
            logger.info("Searching FIRs for date: %s", search_date)
            self._fill_date_fields(search_date)
            if not self._click_search():
                return []
            if not self._has_results_table():
                return []

            # Wait for FIR links to render and stabilize
            start = time.monotonic()
            last_count = -1
            stable_count = 0

            while time.monotonic() - start < 2.0:
                current_count = self._count_fir_links()

                if current_count > 0:
                    if current_count == last_count:
                        stable_count = current_count
                        break
                
                last_count = current_count
                self.page.wait_for_timeout(100)

            if stable_count == 0:
                return []

            return self._handle_pagination()
        except Exception as exc:
            logger.error("Error searching FIRs for %s: %s", search_date, exc)
            return []

    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # FIR Extraction
    # ------------------------------------------------------------------

    def _extract_table_rows(self) -> List[str]:
        """Locate the results table, iterate every data row, extract URL from onclick, and save it immediately."""
        saved: List[str] = []
        fir_rows_detected = 0
        urls_extracted = 0
        urls_saved = 0
        urls_skipped_invalid = 0
        urls_skipped_duplicate = 0
        first_three_firs = []

        root = None
        for ctx in [self.page, *self.page.frames]:
            try:
                rows = ctx.query_selector_all("tr")
                if len(rows) >= 2:
                    root = ctx
                    break
            except Exception:
                continue

        if root is None:
            return saved

        rows = root.query_selector_all("tr")
        
        for row_idx, row in enumerate(rows):
            if row_idx == 0:
                continue

            cells = row.query_selector_all("td")
            if len(cells) < 2:
                continue

            fir_cell = cells[1]

            try:
                fir_text = (fir_cell.inner_text() or "").strip()
            except Exception:
                fir_text = "<unreadable>"

            anchor = fir_cell.query_selector("a")
            if not anchor:
                continue

            fir_rows_detected += 1
            if len(first_three_firs) < 3:
                first_three_firs.append(fir_text)

            try:
                onclick = anchor.get_attribute("onclick") or ""
            except Exception:
                onclick = ""

            try:
                href = anchor.get_attribute("href") or ""
            except Exception:
                href = ""

            import re
            extracted_url = None

            # Try parsing onclick first
            match = re.search(r"window\.open\(\s*['\"]([^'\"]*FIRPrintView\.aspx\?num=[^'\"]+)['\"]", onclick, re.IGNORECASE)
            if match:
                extracted_url = match.group(1)
            elif "firprintview.aspx?num=" in href.lower():
                extracted_url = href

            if extracted_url:
                urls_extracted += 1
                extracted_url = extracted_url.strip()
                if extracted_url.startswith("http"):
                    final_url = extracted_url
                else:
                    base = self.BASE_URL.rstrip('/')
                    path = extracted_url.lstrip('/')
                    final_url = f"{base}/{path}"
                
                # Normalize duplicate slashes (except after 'http:')
                final_url = re.sub(r'(?<!:)//+', '/', final_url)

                # Validate
                valid = True
                if "firprintview.aspx" not in final_url.lower():
                    valid = False
                
                num_match = re.search(r"[?&]num=([^&]+)", final_url)
                if not num_match or not num_match.group(1).strip():
                    valid = False

                if not valid:
                    logger.info("[TABLE] FIR=%r | Invalid URL | Saved=False", fir_text)
                    urls_skipped_invalid += 1
                    continue
                
                saved_ok = bool(self._save_url(final_url))
                if saved_ok:
                    saved.append(final_url)
                    urls_saved += 1
                else:
                    urls_skipped_duplicate += 1

                logger.info("[TABLE] FIR=%r | Saved=%s", fir_text, saved_ok)
            else:
                logger.info("[TABLE] FIR=%r | No extractable URL | Saved=False", fir_text)

        print("\n[TABLE] Summary:")
        print(f"  FIR rows detected      : {fir_rows_detected}")
        print(f"  URLs extracted         : {urls_extracted}")
        print(f"  URLs saved             : {urls_saved}")
        print(f"  Invalid URLs skipped   : {urls_skipped_invalid}")
        print(f"  Duplicate URLs skipped : {urls_skipped_duplicate}\n")

        if fir_rows_detected > 0 and urls_extracted == 0:
            logger.error("[ERROR] FIR rows were detected but no URLs could be extracted.")
            logger.error("First 3 FIRs: %s", ", ".join(first_three_firs))
            
        if urls_extracted > 0 and urls_saved == 0 and urls_skipped_duplicate == 0:
            logger.error("[ERROR] URLs were extracted but none were saved.")

        if urls_saved + urls_skipped_duplicate + urls_skipped_invalid != urls_extracted:
            logger.error("[ERROR] URL accounting mismatch.")

        if not (fir_rows_detected >= urls_extracted >= urls_saved):
            logger.error("[ERROR] Extraction accounting mismatch on result page.")

        return saved

    def _handle_pagination(self) -> List[str]:
        """Walk through all result pages using table-row extraction.
        Returns a deduplicated list of captured FIRPrintView URLs.
        """
        all_urls: List[str] = []
        seen: Set[str] = set()
        page_number = 1

        while True:
            logger.info("[TABLE] Processing result page %s", page_number)

            page_urls = self._extract_table_rows()
            for url in page_urls:
                if url not in seen:
                    seen.add(url)
                    all_urls.append(url)

            logger.info(
                "Result page %s: %s new FIR URL(s) saved.",
                page_number, len(page_urls),
            )

            # Next-page button: check all frames then main page.
            next_button = None
            for ctx in [self.page, *self.page.frames]:
                try:
                    for element in ctx.query_selector_all("a, button"):
                        text = (element.text_content() or "").strip().lower()
                        rel  = (element.get_attribute("rel") or "").lower()
                        aria = (element.get_attribute("aria-label") or "").lower()
                        if self._is_disabled(element):
                            continue
                        if rel == "next" or text in {"next", ">", "»"} or "next" in aria:
                            next_button = element
                            break
                except Exception:
                    continue
                if next_button:
                    break

            if not next_button:
                break

            logger.info("Moving to result page %s...", page_number + 1)
            try:
                next_button.click()
                self._wait_for_load()
                page_number += 1
            except Exception as exc:
                logger.warning("Pagination stopped after page %s: %s", page_number, exc)
                break

        logger.info("Captured %s unique FIR popup URLs from %s page(s).", len(all_urls), page_number)
        return all_urls

    # click_and_capture_fir is no longer used – FIR URLs are captured inside
    # _handle_pagination by clicking each link and intercepting the popup.

    def _show_progress(self, district_name: str, station_name: str, date_str: str, firs_found: int, saved_this_date: int) -> None:
        total_urls = len(self.seen_urls)
        print("\n" + "-" * 40)
        print(f"District               : {district_name}")
        print(f"Current Police Station : {station_name}")
        print(f"Current Date           : {date_str}")
        print(f"FIRs Found             : {firs_found}")
        print(f"URLs Saved             : {saved_this_date}")
        print(f"Total URLs Saved       : {total_urls}")
        print("-" * 40 + "\n")

    def _run_one_search(self, config: Dict) -> None:
        """Run one full district→date→station scrape without touching the browser.

        Called repeatedly by run() so the browser stays open between searches.
        """
        # Initialize all summary / logging variables to prevent NameError/UnboundLocalError
        final_processed_stations = 0
        expected_searches = 0
        completed_searches = 0
        skipped_searches = 0
        unique_urls_saved = 0
        coverage_pct = 0.0
        receipt_status = "UNKNOWN"
        accounting_ok = False
        url_ok = False
        has_skips = False

        self.urls_saved_this_search = 0
        start_url_count = len(self.seen_urls)

        if not self.navigate_to_fir_search():
            logger.error("Could not reach FIR search page. Aborting this search.")
            return

        selected_districts, warnings = self.prompt_for_districts(config.get("district", ""))
        
        # Display selected districts list if count > 1
        if len(selected_districts) > 1:
            print("\n========================================")
            print("Selected Districts")
            print("========================================")
            for idx, (num, d) in enumerate(selected_districts, 1):
                print(f"{idx}. District {num}")
            print("========================================\n")
            
            if warnings:
                print("Warnings:")
                for w in warnings:
                    print(w)
                print()

        start_date, end_date = self.prompt_for_dates(
            config.get("start_date", ""),
            config.get("end_date", ""),
        )
        
        start_url_count = 0
        if self._links_handle:
            self._links_handle.close()
            self._links_handle = None

        districts_to_process = [d for num, d in selected_districts]

        dates = self._date_strings(start_date, end_date)

        cov_districts_selected = set(d.label for d in districts_to_process)
        cov_districts_completed = set()
        cov_districts_skipped = set()
        cov_stations_found = 0
        cov_stations_processed = set()
        cov_stations_skipped = set()
        cov_searches_executed = 0
        cov_urls_collected = 0
        cov_searches_failed = 0
    
        cov_failed_combinations = []
        cov_stations_dropdown_failures = 0
        cov_dates_completed_after_recovery = 0
        cov_coverage_recovered = 0

        skipped_items = []  # list of dicts: {district, station, date, reason}

        previous_first_five = []
        for district in districts_to_process:
            # Initialize dist_num safely at the start of each district loop
            dist_num = "UNKNOWN"
            if 'selected_districts' in locals() and selected_districts:
                match = next((num for num, d in selected_districts if d.label == district.label), None)
                if match is not None:
                    dist_num = match
            if dist_num == "UNKNOWN" and district:
                dist_num = district.value or district.label or "UNKNOWN"

            if not self.select_district(district):
                reason = "District selection failed after 3 attempts"
                logger.error("[SKIP] District '%s' skipped: %s", district.label, reason)
                cov_districts_skipped.add(district.label)
                cov_failed_combinations.append(f"{district.label} (Entire District)")
                skipped_items.append({"district": district.label, "station": None, "date": None, "reason": reason})
                continue

            logger.info("[DISTRICT] Selected: %s", district.label)

            # Retry station list loading up to 3 times
            stations = []
            for load_attempt in range(3):
                stations = self.load_police_stations(previous_first_five, district.label)
                if stations:
                    break
                if load_attempt < 2:
                    logger.warning("[RETRY] Station list empty for '%s', retry %d/3...", district.label, load_attempt + 1)
                    time.sleep(1)

            if not stations:
                reason = "Station dropdown failed to load after 3 attempts"
                logger.error("[SKIP] District '%s' skipped: %s", district.label, reason)
                cov_districts_skipped.add(district.label)
                cov_failed_combinations.append(f"{district.label} (Station list failed)")
                skipped_items.append({"district": district.label, "station": None, "date": None, "reason": reason})
                continue

            expected_searches += len(stations) * len(dates)
            cov_stations_found += len(stations)
            previous_first_five = [opt.label for opt in stations[:5]]
            print(f"\nPolice stations found in {district.label}: {len(stations)}")

            # Outer loop: dates; inner loop: police stations.
            # This matches the portal workflow and reduces repeated form navigation.
            district_recovered = False
            for date_index, date_str in enumerate(dates, 1):
                logger.info("=" * 70)
                logger.info("Processing date %s/%s: %s", date_index, len(dates), date_str)
                logger.info("=" * 70)

                station_index = 0
                while station_index < len(stations):
                    station = stations[station_index]
                    station_index += 1

                    # Resume support: skip already completed station/date combinations
                    key = f"{district.label}|{station.label}|{date_str}"
                    if key in self.completed_keys:
                        cov_searches_executed += 1
                        cov_stations_processed.add(f"{district.label}|{station.label}")
                        continue

                    # Multi-district execution progress display
                    if len(selected_districts) > 1:
                        dist_num = next((num for num, d in selected_districts if d.label == district.label), 1)
                        print("========================================")
                        print(f"District {dist_num} of {len(selected_districts)}\n")
                        print("District:")
                        print(f"{district.label}\n")
                        print("Police Station:")
                        print(f"{station.label}\n")
                        print("Date:")
                        print(f"{date_str}")
                        print("========================================")

                    # Validate station exists before processing; reload with retries if stale
                    current_options = self.get_station_options()
                    exists = any(opt.value == station.value or opt.label == station.label for opt in current_options)
                    if not exists:
                        logger.error("[ERROR] Station '%s' not in dropdown. Reloading...", station.label)
                        reloaded = False
                        for reload_attempt in range(3):
                            stations = self.load_police_stations(previous_first_five, district.label)
                            if stations:
                                reloaded = True
                                break
                            logger.warning("[RETRY] Station reload attempt %d/3 for district '%s'", reload_attempt + 1, district.label)
                            time.sleep(1)

                        if not reloaded:
                            reason = "Station dropdown reload failed"
                            logger.error("[SKIP STATION] %s\nReason: %s", station.label, reason)
                            cov_stations_dropdown_failures += 1
                            cov_stations_skipped.add(f"{district.label}|{station.label}")
                            cov_searches_failed += 1
                            cov_failed_combinations.append(f"{district.label} | {station.label} | {date_str}")
                            skipped_items.append({"district": district.label, "station": station.label, "date": date_str, "reason": reason})
                            district_recovered = True
                            continue
                            
                        # Re-verify after reload
                        previous_first_five = [opt.label for opt in stations[:5]]
                        current_options = self.get_station_options()
                        exists_now = any(opt.value == station.value or opt.label == station.label for opt in current_options)
                        
                        if not exists_now:
                            reason = "Station dropdown reload failed"
                            logger.error("[SKIP STATION] %s\nReason: %s", station.label, reason)
                            cov_stations_dropdown_failures += 1
                            cov_stations_skipped.add(f"{district.label}|{station.label}")
                            cov_searches_failed += 1
                            cov_failed_combinations.append(f"{district.label} | {station.label} | {date_str}")
                            skipped_items.append({"district": district.label, "station": station.label, "date": date_str, "reason": reason})
                            district_recovered = True
                            continue
                            
                        # Successfully recovered the dropdown and found the station
                        district_recovered = True

                    saved_this_date = 0
                    error_message = None
                    firs_found = 0

                    try:
                        if not self.select_police_station(station):
                            raise RuntimeError("station selection failed")

                        fir_urls = self.search_firs_by_date(date_str)
                        cov_searches_executed += 1
                        if district_recovered:
                            cov_coverage_recovered += 1
                        
                        if not fir_urls:
                            print(f"\nNo FIR URLs found for:\nPolice Station: {station.label}\nDate: {date_str}\n")
                            firs_found = 0
                        else:
                            firs_found = len(fir_urls)
                            cov_urls_collected += firs_found
                            
                        cov_stations_processed.add(f"{district.label}|{station.label}")
                        
                        if fir_urls:
                            for final_url in fir_urls:
                                lowered = final_url.lower()
                            if "play.google.com" in lowered or "cctns" in lowered or "login.aspx" in lowered:
                                continue
                            if final_url.rstrip("/") == self.BASE_URL.rstrip("/"):
                                continue
                            if self._save_url(final_url):
                                print("URL Saved")
                                saved_this_date += 1

                        self._mark_date_done(key)
                                
                        station_select = self._station_select()
                        if station_select:
                            current_val = station_select.evaluate("el => el.value")
                            if current_val != station.value:
                                current_text = station_select.evaluate("el => el.selectedIndex >= 0 ? el.options[el.selectedIndex].text : 'None'")
                                logger.warning("[RECOVERY]\nStation selection lost.\nExpected: %s\nActual: %s", station.label, current_text)
                                self.select_police_station(station)
                    except KeyboardInterrupt:
                        raise
                    except ValueError as exc:
                        if "Date validation error" in str(exc) or "Invalid date" in str(exc) or "out of bounds" in str(exc):
                            logger.error("Stopping immediately due to date error: %s", exc)
                            import sys
                            sys.exit(1)
                        error_message = str(exc)
                        reason = f"ValueError: {str(exc)[:120]}"
                        logger.error("[SKIP] %s | %s | %s → %s", district.label, station.label, date_str, reason)
                        cov_searches_failed += 1
                        cov_failed_combinations.append(f"{district.label} | {station.label} | {date_str}")
                        skipped_items.append({"district": district.label, "station": station.label, "date": date_str, "reason": reason})
                    except Exception as exc:
                        error_message = str(exc)
                        reason = f"{type(exc).__name__}: {str(exc)[:120]}"
                        logger.error(
                            "[SKIP] %s | %s | %s → %s",
                            district.label,
                            station.label,
                            date_str,
                            reason,
                        )
                        cov_stations_skipped.add(f"{district.label}|{station.label}")
                        cov_searches_failed += 1
                        cov_failed_combinations.append(f"{district.label} | {station.label} | {date_str}")
                        skipped_items.append({"district": district.label, "station": station.label, "date": date_str, "reason": reason})

                    self._show_progress(district.label, station.label, date_str, firs_found, saved_this_date)

                if district_recovered:
                    cov_dates_completed_after_recovery += 1

            logger.info("=" * 70)
            logger.info("Search complete for district: %s", district.label)
            if district.label not in cov_districts_skipped:
                cov_districts_completed.add(district.label)

            # Print district complete transition header if count > 1
            try:
                if len(selected_districts) > 1:
                    current_idx = -1
                    for idx, (num, d) in enumerate(selected_districts):
                        if d.label == district.label:
                            current_idx = idx
                            break
                    
                    safe_dist_num = locals().get("dist_num", "UNKNOWN")
                    if safe_dist_num is None:
                        safe_dist_num = "UNKNOWN"

                    print("========================================")
                    print(f"District {safe_dist_num} Completed")
                    if current_idx != -1 and current_idx + 1 < len(selected_districts):
                        next_num = selected_districts[current_idx + 1][0]
                        print(f"Moving to District {next_num}...")
                    print("========================================")
            except Exception as e:
                logger.warning("Error printing district summary transition: %s", e)
                print("========================================")
                print("District UNKNOWN Completed")
                print("========================================")

        if self._links_handle:
            self._links_handle.close()
            self._links_handle = None

        total_lines = 0
        unique_lines_set = set()
        links_path = Path(self.LINKS_FILE)
        if links_path.exists():
            with links_path.open("r", encoding="utf-8") as f:
                for line in f:
                    stripped = line.strip()
                    if stripped:
                        total_lines += 1
                        unique_lines_set.add(stripped)

        unique_lines = len(unique_lines_set)
        duplicate_lines = total_lines - unique_lines
        new_written = unique_lines - start_url_count

        status = "PASS"
        if unique_lines != len(self.seen_urls):
            status = "FAIL"
            logger.warning("Mismatch: Unique lines in file (%d) != In-Memory URL Count (%d)", unique_lines, len(self.seen_urls))
        if self.urls_saved_this_search != new_written:
            status = "FAIL"
            logger.warning("Mismatch: urls_saved_this_search (%d) != new URLs written to file (%d)", self.urls_saved_this_search, new_written)

        # Calculate summary/logging variables before printing
        final_processed_stations = len(cov_stations_processed)
        completed_searches = cov_searches_executed
        skipped_searches = cov_searches_failed
        unique_urls_saved = self.urls_saved_this_search
        has_skips = len(cov_districts_skipped) > 0 or len(cov_stations_skipped) > 0 or len(skipped_items) > 0 or skipped_searches > 0
        coverage_pct = (completed_searches / expected_searches * 100.0) if expected_searches > 0 else 0.0
        accounting_ok = (completed_searches + skipped_searches == expected_searches)
        url_ok = (unique_urls_saved <= cov_urls_collected)
        receipt_status = "PASS" if (completed_searches == expected_searches and expected_searches > 0 and not has_skips and accounting_ok and url_ok) else "WARNING"

        if len(cov_districts_completed) + len(cov_districts_skipped) == len(districts_to_process):
            progress_path = Path(self.PROGRESS_FILE)
            progress_path.unlink(missing_ok=True)
            logger.info("Scraping completed successfully. Progress file cleared.")

        try:
            if len(selected_districts) > 1:
                print(f"\n{'=' * 40}")
                print("SCRAPE SUMMARY")
                print(f"{'=' * 40}")
                print(f"Districts Requested\n{len(selected_districts)}\n")
                print(f"Districts Completed\n{len(cov_districts_completed)}\n")
                print(f"Stations Processed\n{final_processed_stations}\n")
                print(f"Stations Skipped\n{len(cov_stations_skipped)}\n")
                print(f"FIR URLs Found\n{self.urls_saved_this_search}\n")
                print(f"Coverage Recovered\n{cov_coverage_recovered}")
                print(f"{'=' * 40}\n")
            else:
                print(f"\n{'=' * 40}")
                print("FINAL SCRAPE SUMMARY")
                print(f"{'=' * 40}")
                print(f"Date Range             : {start_date} -> {end_date}")
                print(f"Districts Processed    : {len(districts_to_process)}")
                print(f"URLs Saved This Run    : {self.urls_saved_this_search}")
                print(f"Total Lines in File    : {total_lines}")
                print(f"Total Unique URLs      : {unique_lines}")
                print(f"Duplicate Lines        : {duplicate_lines}")
                print(f"In-Memory URL Count    : {len(self.seen_urls)}")
                print(f"Status                 : {status}")
                print(f"{'=' * 40}\n")

                # --- SCRAPE COVERAGE RECEIPT ---
                print(f"\n{'=' * 40}")
                print("SCRAPE COVERAGE RECEIPT")
                print(f"{'=' * 40}")
                print(f"Districts Selected        : {len(cov_districts_selected)}")
                print(f"Districts Completed       : {len(cov_districts_completed)}")
                print(f"Districts Skipped         : {len(cov_districts_skipped)}")
                print()
                print(f"Police Stations Found     : {cov_stations_found}")
                print(f"Police Stations Processed : {final_processed_stations}")
                print(f"Police Stations Skipped   : {len(cov_stations_skipped)}")
                print()
                print(f"Dates Processed           : {len(dates)}")
                print()
                print(f"Expected Searches         : {expected_searches}")
                print(f"Completed Searches        : {completed_searches}")
                print(f"Skipped Searches          : {skipped_searches}")
                print()
                print(f"FIR URLs Collected        : {cov_urls_collected}")
                print(f"Stations skipped due to dropdown failure: {cov_stations_dropdown_failures}")
                print(f"Dates completed after recovery: {cov_dates_completed_after_recovery}")
                print(f"Coverage recovered        : {cov_coverage_recovered}")
                print(f"Unique URLs Saved         : {unique_urls_saved}")
                print()
                print(f"Coverage Percentage       : {coverage_pct:.2f}%")
                print(f"Status                    : {receipt_status}")
                print(f"{'=' * 40}")

            # --- ACCOUNTING INVARIANT WARNINGS ---
            if not accounting_ok:
                logger.warning("[WARNING] Coverage accounting mismatch detected.")
                logger.warning("  Completed(%d) + Skipped(%d) = %d, expected %d",
                               completed_searches, skipped_searches,
                               completed_searches + skipped_searches, expected_searches)
            if not url_ok:
                logger.warning("[WARNING] Coverage accounting mismatch detected.")
                logger.warning("  Unique URLs Saved (%d) > FIR URLs Collected (%d)", unique_urls_saved, cov_urls_collected)

            # --- SKIPPED DISTRICTS / STATIONS REPORT ---
            if skipped_items:
                print(f"\n{'=' * 40}")
                print("SKIPPED DISTRICTS / STATIONS")
                print(f"{'=' * 40}")
                from itertools import groupby
                sorted_items = sorted(skipped_items, key=lambda x: (x["district"], x["station"] or "", x["date"] or ""))
                for dist_label, group in groupby(sorted_items, key=lambda x: x["district"]):
                    print(f"District: {dist_label}")
                    for item in group:
                        station_display = item["station"] if item["station"] else "Entire District"
                        date_display = item["date"] if item["date"] else "All Dates"
                        print(f"  Station : {station_display}")
                        print(f"  Date    : {date_display}")
                        print(f"  Reason  : {item['reason']}")
                        print()
                print(f"{'=' * 40}")

            # --- COVERAGE COMPLETENESS WARNING ---
            if has_skips or skipped_searches > 0:
                print("\n[WARNING] Coverage is incomplete. Results may be missing FIR links.")
        except Exception as display_exc:
            logger.error("Failed to display final scrape summary: %s", display_exc)


    def run(self, config: Dict) -> bool:
        try:
            links_path = Path(self.LINKS_FILE)
            val_links_path = Path(self.VALIDATED_LINKS_FILE)
            
            # Load progress before deciding whether to clear files
            self._load_progress()

            if not self.is_resume_run:
                # Always start fresh if not resuming
                links_path.unlink(missing_ok=True)
                val_links_path.unlink(missing_ok=True)
                # Also delete progress file if it exists but is empty
                Path(self.PROGRESS_FILE).unlink(missing_ok=True)
                self.seen_urls = set()
            else:
                logger.info("Resuming run. Preserving links.txt.")

            with sync_playwright() as playwright:
                try:
                    self._start_browser(playwright)

                    # ── OTP login: happens exactly once ──────────────────────
                    if not self.login_with_otp():
                        logger.error("Login failed.")
                        return False

                    self._load_links_after_login()

                    # ── Search loop: repeat without re-launching Chrome ───────
                    first_run = True
                    while True:
                        self._run_one_search(config if first_run else {})
                        first_run = False

                        # ── Post-search menu ─────────────────────────────────
                        if config.get("run_pdf"):
                            logger.info("PDF extraction mode enabled. Skipping interactive menu.")
                            break

                        while True:
                            print("\n" + "=" * 40)
                            print("Search completed successfully.\n")
                            print("What would you like to do?\n")
                            print("[R] Run another search")
                            print("[Q] Quit\n")
                            
                            choice = input("Choice: ").strip().upper()
                            print("=" * 40)
                            
                            if choice in ("R", "Q"):
                                break
                            print("Invalid choice. Please enter R or Q.")

                        if choice == "Q":
                            logger.info("User chose to quit. Closing Chrome.")
                            break

                        # choice == "R": loop again — Chrome stays open
                        logger.info("Starting another search (same browser session).")

                finally:
                    self.stop_browser()

            return True

        except KeyboardInterrupt:
            logger.warning("Interrupted.")
            return False
        except ProfileLockedError as exc:
            logger.error("%s", exc)
            return False
        except Exception as exc:
            logger.error("Fatal error in scraper: %s", exc, exc_info=True)
            return False


def load_config() -> dict:
    config_path = Path("config.json")

    if config_path.exists():
        with config_path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    default_config = {
        "start_date": "2024-01-01",
        "end_date": "2024-01-31",
        "district": "Indore",
    }
    logger.info("Creating default config.json...")
    with config_path.open("w", encoding="utf-8") as handle:
        json.dump(default_config, handle, indent=2)
    return default_config


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="MP Police FIR scraper")
    parser.add_argument(
        "--use-existing-profile",
        action="store_true",
        help="Use an installed Chrome user profile instead of the isolated .chrome-profile directory.",
    )
    parser.add_argument(
        "--chrome-user-data-dir",
        type=Path,
        default=None,
        help="Chrome User Data directory, for example: %%LOCALAPPDATA%%\\Google\\Chrome\\User Data",
    )
    parser.add_argument(
        "--chrome-profile-name",
        default="Default",
        help="Chrome profile directory name to use, for example: Default or Profile 1.",
    )
    parser.add_argument(
        "--run-pdf",
        action="store_true",
        help="Run the PDF extraction pipeline automatically after scraping finishes.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    config = load_config()
    config["run_pdf"] = args.run_pdf
    
    if args.run_pdf:
        PIPELINE_MODE = "run-pdf"
        
    _HERE = Path(__file__).resolve().parent
    pdf_stats_file = _HERE.parent / "Automation-PDF" / "logs" / "pdf_run_stats.json"
    if pdf_stats_file.exists():
        try:
            pdf_stats_file.unlink()
        except OSError:
            pass

    if args.run_pdf:
        print("\n" + "=" * 40)
        print("🚀 MP Police → PDF Automation Pipeline Started")
        print("=" * 40 + "\n")
        print("Stage 1: FIR Link Extraction")
        print("--------------------------------")

    print("Using Links File:")
    print(str(LINKS_FILE.resolve()))
    print()

    logger.info("Starting MP Police FIR Scraper...")
    scraper = FIRScraper(
        headless=False,
        use_existing_profile=args.use_existing_profile,
        chrome_user_data_dir=args.chrome_user_data_dir,
        chrome_profile_name=args.chrome_profile_name,
    )
    GLOBAL_SCRAPER = scraper
    success = scraper.run(config)

    # ── Optional Automatic Handoff to PDF Extraction ──
    if args.run_pdf:
        import sys
        import subprocess

        if not success:
            print("\n[ERROR] Stage 1 failed.")
            print("PDF extraction cancelled.")
            sys.exit(1)

        if scraper.total_saved_this_run == 0:
            print("\n[ERROR] No FIR URLs collected.")
            print("PDF extraction cancelled.")
            sys.exit(0)

        print("\nStage 2: Scrape Completion Check")
        print("--------------------------------")
        print("[STAGE 1 COMPLETE] FIR link extraction finished.")

        print("\nStage 3: Link Validation")
        print("------------------------")

        shared_links_file = Path(scraper.LINKS_FILE)
        validated_links_file = Path(scraper.VALIDATED_LINKS_FILE)

        valid_urls = []
        invalid_count = 0
        duplicate_count = 0
        total_lines = 0
        
        if shared_links_file.exists() and shared_links_file.stat().st_size > 0:
            seen_for_validation = set()
            with open(shared_links_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            total_lines = len(lines)
            for line in lines:
                line_stripped = line.strip()
                if not line_stripped:
                    continue
                if line_stripped in seen_for_validation:
                    duplicate_count += 1
                    continue
                seen_for_validation.add(line_stripped)
                
                if "FIRPrintView.aspx" in line_stripped:
                    valid_urls.append(line_stripped)
                else:
                    invalid_count += 1
                    logger.warning("[WARN] Skipping invalid URL:\n%s", line_stripped)
                    
            with open(validated_links_file, 'w', encoding='utf-8') as f:
                for url in valid_urls:
                    f.write(url + "\n")

        print(f"Total URLs found       : {total_lines}")
        print(f"Valid URLs             : {len(valid_urls)}")
        print(f"Invalid URLs           : {invalid_count}")
        print(f"Duplicate URLs removed : {duplicate_count}")

        if len(valid_urls) == 0:
            print("\n[ERROR] No FIR URLs collected.")
            print("PDF extraction cancelled.")
            sys.exit(1 if not success else 0)

        print("\nStage 4: PDF Automation")
        print("-----------------------")
        
        pdf_project_dir = _HERE.parent / "Automation-PDF"
        venv_python = Path(pdf_project_dir) / ".venv" / "Scripts" / "python.exe"
        python_exec = str(venv_python) if venv_python.exists() else sys.executable

        try:
            subprocess.run([python_exec, "main.py", str(validated_links_file)], cwd=pdf_project_dir, check=True)
            print("\nStage 5: Completion")
            print("-------------------")
            print("[PIPELINE COMPLETE] Scraping and PDF extraction finished successfully.")
            PIPELINE_STATUS = "SUCCESS"
        except subprocess.CalledProcessError as e:
            logger.error(f"PDF extraction failed with exit code {e.returncode}")
            sys.exit(e.returncode)
    else:
        logger.info("Pipeline mode DISABLED. Scraper finished. Run with --run-pdf to automatically extract PDFs.")
        if success:
            PIPELINE_STATUS = "SUCCESS"