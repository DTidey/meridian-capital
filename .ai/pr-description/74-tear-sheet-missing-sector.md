## Spec

- Spec: `docs/specs/74-tear-sheet-missing-sector.md`
- Test plan: `docs/test-plans/74-tear-sheet-missing-sector.md`
- PR draft path: `.ai/pr-description/74-tear-sheet-missing-sector.md`

## Summary

This PR fixes the Layer 7 crash in every nightly run since 2026-12-29. `sorted(sectors)` in
`reporting/tear_sheet.py` raised
`TypeError: '<' not supported between instances of 'float' and 'str'`.

Root cause:
1. On 2026-12-29 the universe refresh removed 2 tickers from `sp500_universe`.
2. `execution/book_sync.py` takes position sectors from `sp500_universe`. A held ticker that
   left the index gets a NULL sector.
3. pandas 3 reads a NULL text value as NaN (a float). The sort cannot compare NaN with text.

The probable tickers with no sector are ARE and MOS. They are in the candidate reports up to
2026-12-28 and are not in the universe after the refresh. A database or Alpaca check must
confirm that the book holds them. GE, IP and NKE have sectors.

Changes:
- `reporting/sectors.py` (new): the "Unknown" label and `sector_label`.
- `reporting/tear_sheet.py`: missing sectors go in one "Unknown" row. Rows sort by label.
- `reporting/position_attribution.py`: a missing sector becomes "Unknown". Two rules apply:
  - Closed trades: the universe sector, else the history sector, else "Unknown". Before, a NaN
    history sector passed through `or "Unknown"`, because NaN is truthy.
  - Open lots: the universe sector, else "Unknown". This is the `main` rule.
- `reporting/win_loss.py`: `by_sector` keeps trades with no sector under "Unknown". Before,
  `groupby` dropped them.

For books where every sector is a non-blank string, the output does not change. A script ran
the three call sites on `main` and on this branch with 30 random string-sector cases:
- Tear sheet text: identical in 30 of 30 cases.
- `_process_ticker` records (96 closed, 39 open): identical in 30 of 30 cases.
- `win_loss.compute` result: identical in 30 of 30 cases.

## Acceptance Criteria

- [x] AC1: `tear_sheet.write` writes a tear sheet with a NULL sector among string sectors.
- [x] AC2: All positions with a missing sector are in one "Unknown" row with correct weights.
- [x] AC3: Sector rows sort by label and do not depend on the database row order.
- [x] AC4: `sector_label` returns the first non-empty string candidate, else "Unknown".
- [x] AC5: `_process_ticker` gives closed trades the universe sector, else the history
  sector, else "Unknown". Open lots get the universe sector, else "Unknown".
- [x] AC6: `win_loss.compute` keeps trades with a missing sector under "Unknown" in `by_sector`.
- [x] AC7: With only non-blank string sectors, the tear sheet, FIFO records and win/loss result
  are the same as on `main`.

## Security Review

- [x] Security considerations reviewed in `docs/specs/74-tear-sheet-missing-sector.md`. No
  meaningful security impact. No new dependencies, configuration or data access.

## Validation

- `make lint`: pass.
- `make test`: 2011 passed.
- `make security`: Bandit is clean. pip-audit fails on pillow 13.0.0 (CVE-2026-137940, no fix
  version listed). This PR does not change any requirements file. The advisory also fails on
  the branch base.
- 8 of the new tests fail on `main`. The 4 tear sheet tests fail with the production
  `TypeError`. `tests/test_reporting_sectors.py` fails at import.
- 2 new tests pass on `main`, because they assert unchanged behavior: open lots outside the
  universe stay "Unknown", and an empty book writes a sheet with no sector table.

## Risks and follow-ups

- Upstream gap, not fixed here: `book_sync` still stores a NULL sector for a held ticker that
  left the index. Options, each a design choice:
  - Keep removed tickers in `sp500_universe` with a flag.
  - Fall back to the latest non-NULL sector in `portfolio_history`.
  - Store "Unknown" in the database.
- `pnl_attribution` and `sector_performance` do not crash. A position with no sector goes to
  the alpha residual or out of the sector table.
- The pillow advisory needs its own packet when a fixed version exists.
