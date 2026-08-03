"""Clean, production-ready Google Chrome launcher for Playwright."""

import logging
import os
import shutil
from pathlib import Path
from typing import Optional, Tuple

from playwright.sync_api import BrowserContext


class ProfileLockedError(RuntimeError):
    """Raised when Chrome user data directory is locked by another process."""
    pass


# Directory that contains this file (extracter-link/).
_HERE = Path(__file__).resolve().parent

CHROME_PROFILE_DIR = _HERE / ".chrome-profile"
DEFAULT_PROFILE_NAME = "Default"

# Ensure the isolated profile directory exists
CHROME_PROFILE_DIR.mkdir(parents=True, exist_ok=True)


def find_chrome_executable() -> Optional[Path]:
    """Locate installed Google Chrome binary automatically."""
    chrome_path = shutil.which("chrome") or shutil.which("chrome.exe")
    if chrome_path and Path(chrome_path).exists():
        return Path(chrome_path)

    for env_name in ("LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)"):
        base = os.environ.get(env_name)
        if base:
            candidate = Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"
            if candidate.exists():
                return candidate
    return None


def default_chrome_user_data_dir() -> Optional[Path]:
    """Locate default Windows Chrome User Data directory."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return None
    user_data_dir = Path(local_app_data) / "Google" / "Chrome" / "User Data"
    return user_data_dir if user_data_dir.exists() else None


def _is_profile_lock_error(exc: Exception) -> bool:
    """Return True ONLY if exception message indicates a ProcessSingleton profile lock."""
    msg = str(exc).lower()
    return any(
        kw in msg
        for kw in (
            "processsingleton",
            "profile is already in use",
            "profile directory is already in use",
            "lock file cannot be created",
            "lock file can not be created",
        )
    )


def close_context_gracefully(context: Optional[BrowserContext], logger: Optional[logging.Logger] = None) -> None:
    """Close browser context gracefully without raising exceptions."""
    if not context:
        return
    log = logger or logging.getLogger(__name__)
    log.info("Closing Playwright browser...")
    try:
        context.close()
        log.info("Browser closed successfully.")
    except Exception:
        pass


def verify_cookies(context: BrowserContext, logger: Optional[logging.Logger] = None) -> int:
    """Return cookie count in current browser context."""
    log = logger or logging.getLogger(__name__)
    try:
        cookies = context.cookies()
        log.info("Cookie check: %s cookie(s) found in browser context.", len(cookies))
        return len(cookies)
    except Exception:
        return 0


def _resolve_profile_settings(
    *,
    profile_dir: Path,
    use_existing_profile: bool,
    chrome_user_data_dir: Optional[Path],
    chrome_profile_name: str,
) -> Tuple[Path, list]:
    if not use_existing_profile:
        user_data_dir = profile_dir.resolve()
        user_data_dir.mkdir(parents=True, exist_ok=True)
        return user_data_dir, []

    user_data_dir = chrome_user_data_dir or default_chrome_user_data_dir()
    if not user_data_dir:
        raise RuntimeError(
            "Chrome user data directory was not provided and default Windows Chrome profile was not found."
        )

    user_data_dir = Path(user_data_dir).expanduser().resolve()
    profile_name = chrome_profile_name or DEFAULT_PROFILE_NAME
    profile_path = user_data_dir / profile_name
    if not user_data_dir.exists():
        raise RuntimeError(f"Chrome user data directory does not exist: {user_data_dir}")
    if not profile_path.exists():
        raise RuntimeError(f"Chrome profile does not exist: {profile_path}")

    return user_data_dir, [f"--profile-directory={profile_name}"]


def launch_chrome_profile_context(
    playwright,
    *,
    profile_dir: Path = CHROME_PROFILE_DIR,
    use_existing_profile: bool = False,
    chrome_user_data_dir: Optional[Path] = None,
    chrome_profile_name: str = DEFAULT_PROFILE_NAME,
    logger: Optional[logging.Logger] = None,
    **kwargs,
) -> BrowserContext:
    """Launch Google Chrome with a persistent reusable profile."""
    log = logger or logging.getLogger(__name__)
    user_data_dir, profile_args = _resolve_profile_settings(
        profile_dir=profile_dir,
        use_existing_profile=use_existing_profile,
        chrome_user_data_dir=chrome_user_data_dir,
        chrome_profile_name=chrome_profile_name,
    )

    log.info("Launching Google Chrome...")
    log.info("Using profile: %s", user_data_dir)

    launch_options = {
        "headless": False,
        "no_viewport": True,
        "accept_downloads": True,
        "args": [
            "--start-maximized",
            "--disable-blink-features=AutomationControlled",
            *profile_args,
        ],
        "ignore_default_args": ["--enable-automation"],
    }

    chrome_executable = find_chrome_executable()
    if chrome_executable:
        launch_options["executable_path"] = str(chrome_executable)
    else:
        launch_options["channel"] = "chrome"

    try:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(user_data_dir),
            **launch_options,
        )
        log.info("Chrome launched successfully.")
        return context
    except Exception as exc:
        if _is_profile_lock_error(exc):
            log.error("Chrome profile is already in use.")
            log.error("Please close the existing Chrome instance using: %s", user_data_dir)
            log.error("Then run again.")
            raise ProfileLockedError(
                f"Chrome profile at '{user_data_dir}' is already in use. Please close active Chrome instances and run again."
            ) from None
        raise exc
