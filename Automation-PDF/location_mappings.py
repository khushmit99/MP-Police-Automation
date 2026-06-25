"""
Optional cleanup maps for district and police station names.

Microsoft ReportViewer PDFs can expose Hindi glyphs through a custom font
encoding, so direct text extraction may return unreadable names. Keep these
maps conservative: add only aliases you have verified.
"""
import re
from typing import Dict, Optional


# Add entries as needed. Keys are aliases seen in PDF text, OCR output, file
# names, or portal metadata. Values are the clean names to save to Excel.
DISTRICT_ALIASES: Dict[str, str] = {
    "agar malwa": "Agar Malwa",
    "agar": "Agar Malwa",
}

THANA_ALIASES: Dict[str, str] = {
    "agar": "Agar",
}


def _key(value: str) -> str:
    value = re.sub(r"\s+", " ", value or "").strip().lower()
    return value


def lookup_location(value: str, aliases: Dict[str, str]) -> Optional[str]:
    """Return a mapped location name when the alias is configured."""
    key = _key(value)
    if not key:
        return None

    if key in aliases:
        return aliases[key]

    # Also allow compact aliases, useful for names with punctuation/hyphens.
    compact_key = re.sub(r"[^a-z0-9\u0900-\u097f]+", "", key)
    for alias, clean_name in aliases.items():
        compact_alias = re.sub(r"[^a-z0-9\u0900-\u097f]+", "", _key(alias))
        if compact_key and compact_key == compact_alias:
            return clean_name

    return None
