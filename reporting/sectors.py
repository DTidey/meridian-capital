"""Sector labels for reporting: one label for a missing or non-string sector."""

from __future__ import annotations

UNKNOWN_SECTOR = "Unknown"


def sector_label(*candidates: object) -> str:
    """First candidate that is a non-blank string, else UNKNOWN_SECTOR.

    pandas 3 reads a NULL sector as NaN (a float), which cannot be sorted with str.
    """
    for value in candidates:
        if isinstance(value, str) and value.strip():
            return value
    return UNKNOWN_SECTOR
