"""Mask Aadhaar numbers so full digits are never returned or stored.

Only numerals are detected (any script). Numbers transcribed as words are not.
"""
import re
import unicodedata

_AADHAAR = re.compile(r"(?<![\w+])(?<!\d[ \-])(\d{4})([ \-]?)(\d{4})([ \-]?)(\d{4})(?![ \-]?\d)")


def _mask(match: re.Match) -> str:
    first, gap1, middle, gap2, last = match.groups()
    digits = "".join(str(unicodedata.digit(c)) for c in first + middle + last)
    # Aadhaar never starts with 0 or 1. An unspaced 91XXXXXXXXXX is a phone number.
    if digits[0] in "01" or (not gap1 and not gap2 and re.fullmatch(r"91[6-9]\d{9}", digits)):
        return match.group(0)
    return f"XXXX XXXX {digits[-4:]}"


def mask_aadhaar(text: str) -> str:
    return _AADHAAR.sub(_mask, text)
