"""MP Police FIR Scraper - Debug mode with diagnostic output."""

import argparse
import json
import logging
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from browser_launcher import (
    CHROME_PROFILE_DIR,
    ProfileLockedError,
    find_chrome_executable,
    launch_chrome_profile_context,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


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
    parser = argparse.ArgumentParser(description="MP Police FIR scraper - Debug mode")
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
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config()

    logger.info("Starting MP Police FIR Scraper (Debug Mode)...")

    try:
        with sync_playwright() as p:
            context = launch_chrome_profile_context(
                p,
                profile_dir=CHROME_PROFILE_DIR,
                use_existing_profile=args.use_existing_profile,
                chrome_user_data_dir=args.chrome_user_data_dir,
                chrome_profile_name=args.chrome_profile_name,
                logger=logger,
            )

            print("\n--- DEBUG INFO ---")
            print(f"Profile directory in use: {context.user_data_dir if hasattr(context, 'user_data_dir') else 'N/A'}")
            print(f"Browser executable path: {find_chrome_executable() or 'using Playwright channel'}")

            page = context.pages[0] if context.pages else context.new_page()
            page.goto("https://citizen.mppolice.gov.in/")

            print(f"Current URL: {page.url}")
            print(f"Number of open pages/tabs: {len(context.pages)}")
            print("--- END DEBUG INFO ---\n")

            print("Browser launched in debug mode. Press Enter to close...")
            input()

            context.close()
    except ProfileLockedError as exc:
        logger.error("[DEBUG MODE] Profile lock error: %s", exc, exc_info=True)


if __name__ == "__main__":
    main()