"""Packet 74: sector_label maps missing or non-string sectors to one label."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
import pytest

from reporting.sectors import UNKNOWN_SECTOR, sector_label


def test_unknown_label_matches_repo_convention():
    assert UNKNOWN_SECTOR == "Unknown"


def test_string_sector_kept():
    assert sector_label("Energy") == "Energy"


@pytest.mark.parametrize("value", [None, float("nan"), np.nan, pd.NA, "", "   ", 3, 1.5])
def test_missing_or_non_string_is_unknown(value):
    assert sector_label(value) == UNKNOWN_SECTOR


def test_first_valid_candidate_wins():
    assert sector_label(None, float("nan"), "Materials", "Energy") == "Materials"


def test_no_candidates_is_unknown():
    assert sector_label() == UNKNOWN_SECTOR


def test_nan_from_pandas_string_column_is_unknown():
    # pandas 3 reads a NULL string as NaN: the trigger for the 2026-12-29 crash
    col = pd.DataFrame({"sector": [None, "Energy"]})["sector"]
    assert [sector_label(v) for v in col] == [UNKNOWN_SECTOR, "Energy"]
