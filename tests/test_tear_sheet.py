"""Packet 44: tear sheet sector exposures with signed position weights."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import sqlalchemy as sa

import analysis.db  # noqa: F401
import execution.db  # noqa: F401
import factors.db  # noqa: F401
import portfolio.db  # noqa: F401
import reporting.db  # noqa: F401
import risk.db  # noqa: F401
from data.db import initialise_schema
from portfolio.db import portfolio_positions
from reporting import tear_sheet
from reporting.db import portfolio_nav


def test_sector_net_weight_signed(tmp_path):
    engine = sa.create_engine(f"sqlite:///{tmp_path / 't.db'}", future=True)
    initialise_schema(engine)
    with engine.begin() as conn:
        for d, nav in [("2026-10-22", 100_000.0), ("2026-10-23", 101_000.0)]:
            conn.execute(portfolio_nav.insert().values(date=d, nav=nav, drawdown_pct=0.0))
        conn.execute(
            portfolio_positions.insert(),
            [
                {"ticker": "A", "direction": "LONG", "weight": 0.05, "sector": "IT"},
                {"ticker": "B", "direction": "SHORT", "weight": -0.03, "sector": "IT"},
            ],
        )
    out = tmp_path / "tear.md"
    tear_sheet.write(engine, {}, output_path=str(out))
    assert "| IT | 5.00% | -3.00% | +2.00% |" in out.read_text()


# ---------------------------------------------------------------------------
# Packet 74: a missing sector must not crash the tear sheet
# ---------------------------------------------------------------------------


def _tear_sheet(tmp_path, positions):
    tmp_path.mkdir(parents=True, exist_ok=True)
    engine = sa.create_engine(f"sqlite:///{tmp_path / 't.db'}", future=True)
    initialise_schema(engine)
    with engine.begin() as conn:
        for d, nav in [("2026-12-28", 100_000.0), ("2026-12-29", 101_000.0)]:
            conn.execute(portfolio_nav.insert().values(date=d, nav=nav, drawdown_pct=0.0))
        if positions:
            conn.execute(portfolio_positions.insert(), positions)
    out = tmp_path / "tear.md"
    tear_sheet.write(engine, {}, output_path=str(out))
    return out.read_text()


def _sector_rows(text):
    section = text.split("## Sector Exposures", 1)[1].split("\n---\n", 1)[0]
    return [ln for ln in section.splitlines() if ln.startswith("| ") and "Sector" not in ln]


def _pos(ticker, direction, weight, sector):
    return {"ticker": ticker, "direction": direction, "weight": weight, "sector": sector}


def test_missing_sector_does_not_crash(tmp_path):
    text = _tear_sheet(
        tmp_path,
        [_pos("XOM", "LONG", 0.04, "Energy"), _pos("ARE", "SHORT", -0.02, None)],
    )
    assert "## Sector Exposures" in text
    assert "## Turnover" in text  # the sheet ran past the sector table


def test_missing_sectors_grouped_under_unknown(tmp_path):
    text = _tear_sheet(
        tmp_path,
        [
            _pos("XOM", "LONG", 0.04, "Energy"),
            _pos("ARE", "SHORT", -0.02, None),
            _pos("MOS", "LONG", 0.03, None),
            _pos("IP", "SHORT", -0.01, "Materials"),
        ],
    )
    rows = _sector_rows(text)
    assert "| Unknown | 3.00% | -2.00% | +1.00% |" in rows
    assert sum(r.startswith("| Unknown |") for r in rows) == 1
    assert not any("nan" in r.lower() or "None" in r for r in rows)


def test_blank_sector_grouped_under_unknown(tmp_path):
    text = _tear_sheet(
        tmp_path,
        [
            _pos("A", "LONG", 0.01, ""),
            _pos("B", "LONG", 0.02, "   "),
            _pos("C", "LONG", 0.03, None),
            _pos("D", "SHORT", -0.01, "Unknown"),
        ],
    )
    assert _sector_rows(text) == ["| Unknown | 6.00% | -1.00% | +5.00% |"]


def test_sector_rows_sorted_independent_of_row_order(tmp_path):
    positions = [
        _pos("A", "LONG", 0.01, "Utilities"),
        _pos("B", "LONG", 0.01, None),
        _pos("C", "LONG", 0.01, "Energy"),
        _pos("D", "LONG", 0.01, "Materials"),
    ]
    first = _sector_rows(_tear_sheet(tmp_path / "a", positions))
    second = _sector_rows(_tear_sheet(tmp_path / "b", positions[::-1]))
    labels = [r.split("|")[1].strip() for r in first]
    assert labels == ["Energy", "Materials", "Unknown", "Utilities"]
    assert first == second


def test_all_null_sectors_single_unknown_row(tmp_path):
    text = _tear_sheet(
        tmp_path,
        [
            _pos("ARE", "SHORT", -0.02, None),
            _pos("MOS", "LONG", 0.03, None),
            _pos("X", "LONG", 0.01, None),
        ],
    )
    assert _sector_rows(text) == ["| Unknown | 4.00% | -2.00% | +2.00% |"]


def test_no_positions_writes_sheet_without_sector_table(tmp_path):
    text = _tear_sheet(tmp_path, [])
    assert "## Sector Exposures" not in text  # existing code skips the section for an empty book
    assert "## Turnover" in text
