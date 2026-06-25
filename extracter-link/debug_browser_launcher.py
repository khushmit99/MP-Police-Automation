"""Chrome launch helpers with diagnostic output."""

import logging
import os
import shutil
from pathlib import Path
from typing import Iterable, Optional, Tuple

from playwright.sync_api import BrowserContext


CHROME_PROFILE_DIR = Path(".chrome-profile")
DEFAULT_PROFILE_NAME = "Default"


def _chrome_executable_candidates() -> Iterable[Path]:
    chrome_path = shutil.which("chrome") or shutil.which("chrome.exe")
    if chrome_path:
        yield Path(chrome_path)

    for env_name in ("LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)"):
        base = os.environ.get(env_name)
        if base:
            yield Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"


def find_chrome_executable() -> Optional[Path]:
    seen = set()
    for candidate in _chrome_executable_candidates():
        resolved = candidate.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        if resolved.exists():
            return resolved
    return None


def default_chrome_user_data_dir() -> Optional[Path]:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return None
    user_data_dir = Path(local_app_data) / "Google" / "Chrome" / "User Data"
    return user_data_dir if user_data_dir.exists() else None


def _resolve_profile_settings(
    *,
    profile_dir: Path,
    use_existing_profile: bool,
    chrome_user_data_dir: Optional[Path],
    chrome_profile_name: str,
) -> Tuple[Path, list, str]:
    if not use_existing_profile:
        user_data_dir = profile_dir.resolve()
        user_data_dir.mkdir(parents=True, exist_ok=True)
        return user_data_dir, [], f"isolated profile at {user_data_dir}"

    user_data_dir = chrome_user_data_dir or default_chrome_user_data_dir()
    if not user_data_dir:
        raise RuntimeError(
            "Chrome user data directory was not provided and the default Windows Chrome profile was not found."
        )

    user_data_dir = Path(user_data_dir).expanduser().resolve()
    profile_name = chrome_profile_name or DEFAULT_PROFILE_NAME
    profile_path = user_data_dir / profile_name
    if not user_data_dir.exists():
        raise RuntimeError(f"Chrome user data directory does not exist: {user_data_dir}")
    if not profile_path.exists():
        available_profiles = sorted(
            path.name
            for path in user_data_dir.iterdir()
            if path.is_dir() and (path.name == "Default" or path.name.startswith("Profile "))
        )
        available = ", ".join(available_profiles) if available_profiles else "none found"
        raise RuntimeError(f"Chrome profile does not exist: {profile_path}. Available profiles: {available}")

    args = [f"--profile-directory={profile_name}"]
    return user_data_dir, args, f"existing Chrome profile '{profile_name}' at {profile_path}"


def launch_chrome_profile_context(
    playwright,
    *,
    profile_dir: Path = CHROME_PROFILE_DIR,
    use_existing_profile: bool = False,
    chrome_user_data_dir: Optional[Path] = None,
    chrome_profile_name: str = DEFAULT_PROFILE_NAME,
    logger: Optional[logging.Logger] = None,
) -> BrowserContext:
    """Launch installed Google Chrome with a persistent reusable profile."""
    log = logger or logging.getLogger(__name__)
    user_data_dir, profile_args, profile_label = _resolve_profile_settings(
        profile_dir=profile_dir,
        use_existing_profile=use_existing_profile,
        chrome_user_data_dir=chrome_user_data_dir,
        chrome_profile_name=chrome_profile_name,
    )

    launch_options = {
        "headless": False,
        "no_viewport": True,
        "accept_downloads": True,
        "args": ["--start-maximized", *profile_args],
        "ignore_default_args": ["--enable-automation"],
    }

    chrome_executable = find_chrome_executable()
    if chrome_executable:
        log.info("Browser executable path: %s", chrome_executable)
    else:
        log.info("Browser executable path: using Playwright channel")

    try:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            channel="chrome",
            **launch_options,
        )
        browser = context.browser
        version = browser.version if browser else "unknown"
        log.info("Using Google Chrome channel, version: %s", version)
        log.info("Chrome user data directory: %s", user_data_dir)
        log.info("Chrome profile: %s", profile_label)
    except Exception as channel_error:
        if not chrome_executable:
            raise RuntimeError(
                "Installed Google Chrome was not found. Install Google Chrome or add chrome.exe to PATH; "
                "bundled Playwright Chromium is intentionally not used for OTP login."
            ) from channel_error

        log.warning("Chrome channel launch failed; retrying with executable: %s", chrome_executable)
        try:
            context = playwright.chromium.launch_persistent_context(
                user_data_dir=str(user_data_dir),
                executable_path=str(chrome_executable),
                **launch_options,
            )
        except Exception as executable_error:
            if use_existing_profile:
                raise RuntimeError(
                    "Could not launch Chrome with the existing profile. Close all Chrome windows using this "
                    "profile, then retry. Chrome locks active profiles and Playwright cannot control a normal "
                    "Chrome window that was not started by this scraper."
                ) from executable_error
            raise
        browser = context.browser
        version = browser.version if browser else "unknown"
        log.info("Using local Google Chrome executable, version: %s", version)
        log.info("Chrome user data directory: %s", user_data_dir)
        log.info("Chrome profile: %s", profile_label)

    return context


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    print("Starting debug mode...")

    with sync_playwright() as p:
        context = launch_chrome_profile_context(p)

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