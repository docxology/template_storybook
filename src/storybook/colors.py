"""Strict six-digit hexadecimal RGB color validation."""

from __future__ import annotations

import re

_HEX_RGB = re.compile(r"#[0-9A-Fa-f]{6}")


def validate_hex_rgb(value: object, *, field: str) -> str:
    """Return a normalized ``#rrggbb`` value or raise a field-specific error."""
    if not isinstance(value, str) or _HEX_RGB.fullmatch(value) is None:
        raise ValueError(f"{field} must be a six-digit RGB hex color such as #1a2b3c, got {value!r}")
    return value.lower()
