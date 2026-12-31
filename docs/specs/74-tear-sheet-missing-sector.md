# Tear Sheet Missing-Sector Crash

**Spec file:** `docs/specs/74-tear-sheet-missing-sector.md`
**Spec slug:** tear-sheet-missing-sector
**Status:** Done
**Owner:** DTidey
**Date:** 2026-12-31

## Problem statement
- Layer 7 crashes in every nightly run since 2026-12-29. Layers 1 to 6 complete.
- The crash is `TypeError: '<' not supported between instances of 'float' and 'str'`.
  `sorted(sectors)` in `reporting/tear_sheet.py:222` raises it.
- `main` has no code change since 2026-12-16. The trigger is data.
- Cause chain:
  1. On 2026-12-29 the Layer 1 universe refresh removed 2 tickers from `sp500_universe`
     ("Universe: removed 2 tickers no longer in S&P 500" in `output/run.log`).
  2. `execution/book_sync.py` takes each position's sector from `sp500_universe`. A held ticker
     that is not in the universe gets a NULL sector in `portfolio_positions` and
     `portfolio_history`.
  3. pandas 3 reads a NULL string as NaN (a float). `sorted()` cannot compare NaN with `str`.
- The two removed tickers are probably ARE and MOS. Both are in the candidate reports up to
  2026-12-28 and are not in the universe after 2026-12-29. This spec cannot confirm that the
  book holds them, because the check needs the database or Alpaca.
- GE, IP and NKE all have a sector in the 2026-12-30 scored universe. They are not the cause.
- Goal: the tear sheet and the other reporting sector groupings handle a missing sector.

## Scope
In scope:
- `reporting/sectors.py` (new): the shared "Unknown" label and a `sector_label` helper.
- `reporting/tear_sheet.py`: the Sector Exposures table groups missing sectors under "Unknown".
- `reporting/position_attribution.py`: a missing sector becomes "Unknown". Two rules apply:
  - Closed trades: the universe sector, else the history row sector, else "Unknown". Before
    this change, a NaN history sector passed through, because NaN is truthy in
    `row.get("sector") or "Unknown"`.
  - Open lots: the universe sector only, else "Unknown". This is the `main` rule. The change
    only maps a None universe sector to "Unknown".
- When every sector is a non-blank string, the output of each changed call site does not
  change.
- `reporting/win_loss.py`: `by_sector` groups trades with a missing sector under "Unknown".
  Before this change, `groupby` dropped those trades from `by_sector`.

Out of scope / non-goals:
- The upstream sector gap in `execution/book_sync.py` and `data/universe.py`. Each fix needs a
  design choice (see Decision log).
- `reporting/pnl_attribution.py` and `reporting/sector_performance.py`. They iterate the
  configured sector ETF map. A missing sector does not crash them. A position with no sector
  goes to the alpha residual (Brinson) or out of the sector table. A change there changes the
  attribution method.
- A data repair of the stored NULL sectors.

## Assumptions
- "Unknown" is the label that the repo already uses for a missing sector
  (`run_portfolio.py`, `portfolio/mvo_optimizer.py`, `reporting/position_attribution.py`).
- A sector is valid only when it is a non-empty string after whitespace is stripped.

## Proposed behavior / API
### Public interface
- `reporting.sectors.UNKNOWN_SECTOR = "Unknown"`.
- `reporting.sectors.sector_label(*candidates) -> str`: the first candidate that is a
  non-empty string, else `UNKNOWN_SECTOR`. None, NaN, `pd.NA`, numbers and blank strings are
  not valid.
- `reporting.tear_sheet.write`: no signature change.
- `reporting.position_attribution._process_ticker`: no signature change.
- `reporting.win_loss.compute`: no signature change.

### Inputs / outputs
- Tear sheet Sector Exposures: one row per sector label, in ascending string order. All
  positions with a missing sector are in one "Unknown" row.
- Closed position trades: the universe sector, else the history row sector, else "Unknown".
- Open lots: the universe sector, else "Unknown". Open lots do not use the history sector.
- Win/loss `by_sector`: includes an "Unknown" key for trades with a missing sector.
- Error handling: no new exceptions.

### Examples
```python
sector_label("Energy")                 # "Energy"
sector_label(float("nan"))             # "Unknown"
sector_label(None, "Materials")        # "Materials"
sector_label("  ")                     # "Unknown"
```

## Acceptance criteria
- AC1: `tear_sheet.write` writes a tear sheet when `portfolio_positions` has a NULL sector
  among string sectors.
- AC2: The tear sheet puts all positions with a missing sector in one "Unknown" row, with the
  correct long, short and net weights.
- AC3: The Sector Exposures rows are in ascending order of the sector label. The order does not
  depend on the order of the database rows.
- AC4: `sector_label` returns the first non-empty string candidate, else "Unknown", for None,
  NaN, `pd.NA`, non-string and blank values.
- AC5: `_process_ticker` applies two sector rules:
  - A closed trade gets the universe sector, else the history sector, else "Unknown".
  - An open lot gets the universe sector, else "Unknown".
  - A ticker that is not in the universe and has a NaN history sector gets "Unknown" for both.
- AC6: `win_loss.compute` puts closed trades with a missing sector under "Unknown" in
  `by_sector`, and does not drop them.
- AC7: When every sector is a non-blank string, the tear sheet, the FIFO records and the
  win/loss result are the same as on `main`.

## Security considerations
- Auth/authz impact: none.
- Input handling or injection risk: none. Sector values only go to a Markdown table and to
  dictionary keys.
- Secrets or credential handling: none. No new configuration.
- Data exposure or privacy impact: none. The tear sheet shows the same data.
- File system access impact: none. The tear sheet path does not change.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new dependencies.
- Security notes for reviewers/testers: no meaningful security impact.

## Edge cases
- All positions have a missing sector: the table has one "Unknown" row.
- A sector is an empty or blank string: it goes in the "Unknown" row.
- A sector is the literal string "Unknown": it shares the "Unknown" row with missing sectors.
- No positions: the Sector Exposures section is not written (no change). Test:
  `test_no_positions_writes_sheet_without_sector_table`.

## Test guidance
- AC1 -> `tests/test_tear_sheet.py::test_missing_sector_does_not_crash`
- AC2 -> these tests in `tests/test_tear_sheet.py`:
  - `test_missing_sectors_grouped_under_unknown`
  - `test_blank_sector_grouped_under_unknown`
  - `test_all_null_sectors_single_unknown_row`
- AC3 -> `tests/test_tear_sheet.py::test_sector_rows_sorted_independent_of_row_order`
- AC4 -> `tests/test_reporting_sectors.py`
- AC5 -> these tests in `tests/test_reporting_fifo.py`:
  - `test_fifo_nan_history_sector_is_unknown`
  - `test_fifo_history_sector_used_when_not_in_universe`
  - `test_fifo_universe_none_sector_falls_back_to_history`
- AC6 -> `tests/test_reporting_win_loss.py::test_by_sector_groups_missing_as_unknown`
- AC7 -> these checks:
  - The existing tests in `tests/test_tear_sheet.py`, `tests/test_reporting_fifo.py` and
    `tests/test_reporting_win_loss.py`, which use string sectors only.
  - A comparison script that runs the three call sites on `main` and on the branch with random
    string-sector inputs. The outputs must be identical.

## Decision log
- 2026-12-31: Reuse the existing "Unknown" label. Missing sectors share one row.
- 2026-12-31: Sort labels alphabetically. "Unknown" gets no special position. This keeps the
  order simple and deterministic.
- 2026-12-31: Do not change `execution/book_sync.py` or `data/universe.py` in this packet.
  The options need a design choice:
  - Keep removed tickers in `sp500_universe` with a flag, so that held tickers keep a sector.
  - In `book_sync`, fall back to the latest non-NULL sector in `portfolio_history`.
  - In `book_sync`, store "Unknown" instead of NULL. This hides the gap in the database.
- 2026-12-31: Open lots keep the `main` rule (universe sector only). A review found that the
  first version used the history sector for open lots. That changed the output for books with
  only string sectors.
- 2026-12-31: No database access from the worktree. The missing-sector tickers come from the
  run log and the report files, not from a query.
