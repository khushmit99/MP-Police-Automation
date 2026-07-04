"""Chrome launch helpers for Playwright."""

import logging
import os
import shutil
from pathlib import Path
from typing import Iterable, Optional, Tuple

from playwright.sync_api import BrowserContext


# Directory that contains this file (extracter-link/).
_HERE = Path(__file__).resolve().parent

CHROME_PROFILE_DIR = _HERE / ".chrome-profile"
DEFAULT_PROFILE_NAME = "Default"

# Ensure the profile directory exists so Playwright can use it immediately
CHROME_PROFILE_DIR.mkdir(parents=True, exist_ok=True)


def close_context_gracefully(context: BrowserContext, logger: Optional[logging.Logger] = None) -> None:
    """Close a persistent browser context, tolerating the case where Chrome was
    already closed manually by the user.

    Playwright raises an error when you call context.close() on a browser that
    has already been shut down.  Catching it here ensures cookies/local-storage
    that *were* written during the session are not lost (they are flushed by
    Chrome itself on exit; Playwright's close() just sends the CDP command).
    """
    log = logger or logging.getLogger(__name__)
    try:
        context.close()
        log.info("Browser context closed gracefully – session data written to profile.")
    except Exception as exc:
        msg = str(exc).lower()
        if "closed" in msg or "connection" in msg or "target" in msg:
            log.info(
                "Browser was already closed by the user – "
                "Chrome wrote session data to disk on exit."
            )
        else:
            log.warning("Unexpected error while closing browser context: %s", exc)


def verify_cookies(context: BrowserContext, logger: Optional[logging.Logger] = None) -> int:
    """Return the number of cookies in the current context and log them.

    Call this right after the user confirms OTP login to verify that the
    session was established and will be persisted to the profile directory.
    """
    log = logger or logging.getLogger(__name__)
    try:
        cookies = context.cookies()
        log.info("Cookie check: %s cookie(s) found in browser context.", len(cookies))
        for cookie in cookies:
            log.debug("  cookie: %s=%s (domain=%s)", cookie.get("name"), cookie.get("value", "")[:20], cookie.get("domain"))
        if not cookies:
            log.warning(
                "No cookies found after login. "
                "The session may not have been established correctly."
            )
        return len(cookies)
    except Exception as exc:
        log.warning("Could not read cookies: %s", exc)
        return 0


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

    try:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            channel="chrome",
            **launch_options,
        )
        browser = context.browser
        version = browser.version if browser else "unknown"
        log.info("Using Google Chrome channel, version: %s", version)
        log.info("Chrome user data directory (absolute): %s", user_data_dir)
        log.info("Chrome profile: %s", profile_label)
        print(f"[Profile] {user_data_dir}")
        return context
    except Exception as channel_error:
        chrome_executable = find_chrome_executable()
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
    log = logging.getLogger(__name__)
    print("Starting minimal test mode...")

    with sync_playwright() as p:
        context = launch_chrome_profile_context(p)
        page = context.pages[0] if context.pages else context.new_page()
        page.goto("https://citizen.mppolice.gov.in/")
        print("Browser launched in test mode.")
        print("Complete OTP login if needed, then press Enter to close and save session...")
        input()
        cookie_count = verify_cookies(context, log)
        print(f"Cookies in session: {cookie_count}")
        close_context_gracefully(context, log)
        print("Session saved. Profile directory:", CHROME_PROFILE_DIR.resolve())

