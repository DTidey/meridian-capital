# Changelog 2026-12-31

## Packet 74: tear sheet missing-sector crash

- **The trigger is the 2026-12-29 universe refresh.** The run log shows "Universe: removed 2
  tickers no longer in S&P 500" on 2026-12-29. `execution/book_sync.py` takes position sectors
  from `sp500_universe`, so a held ticker that left the index gets a NULL sector.
- **The probable tickers are ARE and MOS.** They are in the candidate reports up to 2026-12-28
  and are not in the universe after the refresh. GE, IP and NKE have sectors. The worktree has
  no `DATABASE_URL`, so no query confirms the book.
- **NaN, not None.** pandas 3 infers the `str` dtype for text columns, and its missing value is
  NaN. A NULL from the database becomes a float, so `sorted()` fails with
  "'<' not supported between instances of 'float' and 'str'".
- **One helper, three call sites.** `reporting/sectors.py` holds the "Unknown" label that
  `run_portfolio.py` and `position_attribution.py` already use. The tear sheet, the FIFO builder
  and win/loss use it.
- **NaN is truthy.** `row.get("sector") or "Unknown"` in `position_attribution.py` passed NaN
  through. The helper accepts only non-blank strings.
- **Two FIFO rules, as on `main`.** Closed trades use the universe sector, else the history
  sector, else "Unknown". Open lots use the universe sector, else "Unknown". The first version
  gave open lots the history sector too. A review found that this changed the output for a
  ticker outside the universe with a string history sector. Round 2 restores the `main` rule.
- **Equivalence check.** A script ran the tear sheet, `_process_ticker` and `win_loss.compute`
  on `main` and on the branch with 30 random string-sector cases. All outputs were identical.
  The same script found the open-lot difference in the round-1 commit.
- **win/loss grouping.** `groupby` drops NaN keys, so trades with no sector were missing from
  `by_sector`. They now count under "Unknown".
- **Upstream not changed.** Each upstream fix needs a design choice: keep removed tickers in the
  universe with a flag, fall back to the last known sector from `portfolio_history`, or store
  "Unknown" in the database. The spec records the options.
- **pnl_attribution and sector_performance not changed.** They iterate the configured sector ETF
  map and do not crash. A change there changes the attribution method.
