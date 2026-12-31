# Test Plan: tear-sheet-missing-sector

Path: `docs/test-plans/74-tear-sheet-missing-sector.md`

## What changed
- `reporting/sectors.py` (new): `UNKNOWN_SECTOR` and `sector_label`.
- `reporting/tear_sheet.py`: Sector Exposures maps each sector through `sector_label` before
  the sort.
- `reporting/position_attribution.py`: trade sector is the universe sector, else the history
  sector, else "Unknown". Open lots use the same rule.
- `reporting/win_loss.py`: `by_sector` groups on the `sector_label` value.

## Acceptance criteria coverage
- AC1: `tests/test_tear_sheet.py::test_missing_sector_does_not_crash`
- AC2: these tests in `tests/test_tear_sheet.py`:
  - `test_missing_sectors_grouped_under_unknown`
  - `test_blank_sector_grouped_under_unknown`
- AC3: `tests/test_tear_sheet.py::test_sector_rows_sorted_independent_of_row_order`
- AC4: `tests/test_reporting_sectors.py` (all tests)
- AC5: these tests in `tests/test_reporting_fifo.py`:
  - `test_fifo_nan_history_sector_is_unknown`
  - `test_fifo_history_sector_used_when_not_in_universe`
  - `test_fifo_universe_none_sector_falls_back_to_history`
- AC6: `tests/test_reporting_win_loss.py::test_by_sector_groups_missing_as_unknown`

## Edge cases
- From spec: all positions have a missing or blank sector. The table has one "Unknown" row
  (`test_blank_sector_grouped_under_unknown`).
- From spec: a literal "Unknown" sector shares the row with missing sectors
  (`test_blank_sector_grouped_under_unknown`).
- From spec: no positions. Existing tests cover the unchanged path.
- Additional adversarial cases:
  - The same positions in reverse database order give the same table
    (`test_sector_rows_sorted_independent_of_row_order`).
  - A NaN that comes from a pandas 3 `str` column, the production trigger, maps to "Unknown"
    (`test_nan_from_pandas_string_column_is_unknown`).
  - `pd.NA`, numbers and whitespace-only strings map to "Unknown"
    (`test_missing_or_non_string_is_unknown`).
  - A universe entry with a None sector does not hide a valid history sector
    (`test_fifo_universe_none_sector_falls_back_to_history`).
  - No "nan" or "None" text reaches the tear sheet
    (`test_missing_sectors_grouped_under_unknown`).

## Notes
- The FIFO fixtures build the sector column with the pandas `str` dtype. A plain `None` stays a
  Python None and does not reproduce the production NaN.
- Checked against `main`: 8 of the new tests fail there. The 4 tear sheet tests fail with the
  production `TypeError`. `tests/test_reporting_sectors.py` fails at import.
- No test touches the live database, Alpaca or `output/`. The tear sheet tests use SQLite in
  `tmp_path`.

## Commands
```bash
make lint
make test
make security
```
