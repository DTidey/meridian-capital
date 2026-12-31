# Changelog

This file records intentionally published project milestones.

Release policy:
- Development packet numbers like `01-data-ingestion` are not release numbers.
- Release versions use `MAJOR.MINOR.PATCH` formatting such as `0.1.0`.
- A new release section is created only when explicitly requested.
- Changes can accumulate under `Unreleased` until a release is intentionally cut.

## Unreleased

### Added
- Reasoning-model support for LLM calls (GPT-5/GPT-6, o-series): no temperature, extra output
  headroom, configurable effort; model-aware analysis cache; GPT-6 prices (packet
  `28-reasoning-model-support`).
- Ticker page valuation (packet `21-ticker-valuation`): market cap, enterprise value, P/E,
  EV/EBIT, price/book, FCF yield and dividend yield from the latest price and trailing four
  quarters.
- Ticker page filing viewer (packet `20-filing-viewer`): read any recent 10-K, 10-Q or 8-K,
  converted from the EDGAR original with real paragraphs and tables, with an optional gpt-4o-mini
  summary that is saved, costed and checked for figures not in the filing.
- Seven-layer pipeline: data ingestion, factor scoring, AI analysis, portfolio
  construction, risk management, order execution, reporting and dashboard.
- Initial spec-first workflow integration: specs `01`–`07` document all seven layers
  with acceptance criteria, companion test plans, and PR drafts.
- Ticker page shows institutional holdings, the combined signal and direction, factor
  sub-scores, AI analysis write-ups, SEC filings and the latest earnings release, plus estimate
  and short-interest history and insider cluster flags (packet `18-ticker-page-additions`).
- Selectable LLM provider (`llm.provider` in `config.yaml`): OpenAI direct or OpenRouter.
  All LLM call sites share one client factory; cost tracking uses OpenRouter's reported cost
  when present (packet `09-openrouter-provider`).
- `LLM_PROVIDER` env var overrides `llm.provider`, so a machine can switch provider via `.env`
  without editing `config.yaml` (packet `12-llm-provider-env`).

### Changed
- CI runs again when a user edits a PR description, title or base branch. A changed
  acceptance-criteria tick list or spec link now updates the `CI / test` result without a new
  push. The required check name does not change (packet `72-ci-on-pr-edit`).
- The auto-approve and Dependabot auto-merge workflows run on `pull_request`, not
  `pull_request_target`, because GitHub blocks `pull_request_target` in public repositories
  from 2026-12-02. Permissions, conditions and steps do not change (packet
  `71-pull-request-workflows`).
- Commit messages and PR titles follow Conventional Commits 1.0.0, as `AGENTS.md` states. The
  new `PR Title Check` workflow checks PR titles and skips Dependabot PRs (packet
  `70-conventional-commits`).
- Market holidays (packet `68-holiday-skip`): `run_all.py` checks the score date before
  Layer 1 (weekends locally, weekdays against Alpaca's trading calendar) and on a closed day
  prints `Market closed on <date> (<reason>): skipping the nightly run` and exits 0 instead of
  failing at Layer 2's SPY guard. Calendar errors and socket timeouts (5 s connect / 10 s
  read) never skip (WARNING, then run); `--ignore-market-calendar` forces a run; the score
  date is resolved once and passed with `--date` to Layers 2-6 and Book sync. A score date
  other than the run date (backfill `scoring.score_date`) stops the run before any layer,
  with any flags, so no layer writes the halt lock, risk state, approvals, book or NAV for a
  past date.
- yfinance inplace warnings (packet `65-remove-yf-inplace-filter`): the packet 55 filter is
  removed because yfinance 1.8.0 no longer calls pandas with `inplace`; a test runs the Layer 1
  download path through real yfinance on stubbed responses and fails on any pandas deprecation.
- Layer 4 churn (packet `64-churn-hysteresis`): an incumbent buffer keeps a held name while it
  is a candidate on the same side with side rank <= `portfolio.incumbent_exit_rank` (35); new
  names still enter at the top 20 and the book size is unchanged. Layer 2 regime weights blend
  linearly across VIX bands (low_vol 13-17, high_vol 20-30) on the mean of the last 5 VIX
  closes instead of switching on one close; `regime_state` stores the smoothed VIX and the
  blend shares; `vix_below` / `vix_above` (never read) are replaced by validated band edges.
  New read-only replay `python -m portfolio.churn_replay`. Replay over 2026-10-27 to 11-09:
  name exits 92 -> 32, round trips within 2 nights 61 -> 14.
- Order limit band (packet `60-order-fill-rate`): queued DAY limits at the score date's close
  +/- 1.5% (was 0.5%, which missed every overnight gap above 0.5%); a band outside (0, 5%]
  stops Layer 6 before any order.
- Turnover budget (packet `57-turnover-build-up`): the 30% per-run budget limits rotation
  only; moving each book toward its target gross (building from cash, or de-risking) is
  exempt. Trimmed trades are recorded as `TRIMMED` approvals and Layer 4 prints a turnover
  summary. On the 2026-11-04 book this keeps 38 of 40 trades instead of 16.
- Tail risk and earnings cuts (packet `58-layer5-target-cuts`): REDUCE_GROSS is a book-level
  gross scale in Layer 4 (150% -> 120% in CAUTION, 75% in STRESS) instead of a cut to the
  targets of the names trading that night; Layer 5 no longer edits approvals. The earnings
  haircut happens once, in the Layer 4 optimiser; pre-trade no longer halves the target and
  runs every check on earnings-window names. Planned adds are no longer turned into reductions.
- Code fallbacks for LLM models now default to GPT-6 via `analysis.llm.DEFAULT_MODEL` /
  `DEFAULT_MODEL_CHEAP`, kept equal to `config.yaml` by a test (packet `35-model-defaults`).
- Scoring analyzers moved to GPT-6 after a 50-ticker shadow test: earnings and risk on gpt-6-sol,
  filing and insider on gpt-6-luna (packet `34-gpt6-scoring-analyzers`).
- Database credentials moved out of `config.yaml` into `.env`: `DATABASE_URL` is now required by
  every entry point (no config or SQLite fallback), logged URLs mask the password,
  `docker-compose.yml` is removed and the docs describe the remote server; deprecated
  `datetime.utcnow()` replaced (packet `32-remote-db-housekeeping`).
- AI risk score now comes from the average severity of the listed material risks instead of the
  single overall label (nearly always HIGH); no score when no risks are listed (packet
  `31-risk-score-severity-mix`).
- JARVIS, LP letter, weekly commentary and sector reports use gpt-6-sol; filing summaries use
  gpt-6-luna. Scoring analyzers unchanged (packet `29-gpt6-non-trading`).
- Reference docs, README and `.env.example` brought up to date; `docs/README.md` separates
  living references from historical records (packet `27-reference-docs-refresh`).
- Growth factor revenue acceleration is now the trend of up to four YoY growth points (needs 4
  to 8 stored quarters), and fundamentals refreshes no longer blank stored figures (packet
  `26-acceleration-trend`).
- `CLAUDE.md` imports `AGENTS.md` and `10Rules.md`; specs and test plans 09-12 brought up to the
  `.ai/templates` structure after a Reviewer pass (packet `13-agent-guidance-compliance`).
- `10Rules.md` merged into `AGENTS.md` and deleted; `AGENTS.md` is now the single source of
  agent rules (packet `14-merge-10rules-into-agents`).

### Security
- filelock 4.2.4 -> 4.3.0 (dev only) clears CVE-2026-144333 to CVE-2026-144405 (30
  advisories), which failed `make security` on `main` and every PR (packet
  `73-filelock-cve-repin`).
- virtualenv 21.14.12 -> 21.14.13 (dev only, via pre-commit) clears PYSEC-2026-4402, which
  failed `make security` on `main` and every PR (packet `69-virtualenv-cve`).
- soupsieve 2.9 -> 4.0 (via beautifulsoup4) clears CVE-2026-126192 and CVE-2026-126190, which
  failed `make security` on every PR (packet `67-soupsieve-4`).
- filelock 3.29.4 -> 4.2.4 (dev only) clears three new advisories that failed `make security`
  on every PR (packet `47-filelock-4`).
- pillow 12.3.0 -> 13.0.0 (with streamlit 1.66.1, the first to allow it) and virtualenv
  21.14.5 -> 21.14.12 clear 24 pillow and two virtualenv advisories; the packet 36 pip-audit
  ignores are removed, so `make security` ignores nothing (packet `45-pillow-13-virtualenv`).
- certifi raised to 2026.10.19; eight pillow 12.3.0 advisories ignored by name in
  `make security` until streamlit allows pillow 13 (none reachable: no code opens images), with
  a test that forces their removal then (packet `36-pillow-certifi-advisories`).
- Raised indirect-dependency pins (anyio, gitpython, msgpack, pillow, soupsieve, urllib3,
  virtualenv) to clear pip-audit advisories (packet `10-dependency-security-bumps`).

### Fixed
- Layer 7 missing sector (packet `74-tear-sheet-missing-sector`): the tear sheet crashed with
  `TypeError` when a position had no sector. pandas 3 reads a NULL sector as NaN, and the sector
  sort cannot compare NaN with text. The tear sheet, the FIFO trade builder and the win/loss
  `by_sector` slice now put a missing sector under "Unknown". Open lots keep the universe-only
  sector. Output for books with only string sectors does not change.
- Pre-trade sector check and Layer 4 sector / position limits (packet
  `66-pretrade-sector-gross`): check 5 summed every sector of the pro-forma book, so one sector
  over 25% (Industrials 26.9% on 2026-11-12) rejected every opening trade in every sector; it
  now checks the trade's own sector only and rejects only trades that add to their own size.
  Both optimisers now cap each sector's combined long + short gross at the pre-trade limit
  (`risk.pre_trade.max_sector_pct`, one shared value; they only capped each side before), and
  `generate_trades` keeps whole-share targets within that limit and the 5% position limit, so
  Layer 4 no longer plans trades the pre-trade check rejects (Industrials adds; CF, DVA, AIZ).
  Limit values unchanged.
- Held prices in Layer 4 (packet `63-held-prices-layer4`): a held name that left the LONG/SHORT
  candidate list was priced at 0.00 with a $0 cost estimate, so its trade counted as $0 in the
  turnover budget and the build-up gap. Layer 4 now loads prices for candidates plus held
  tickers (the optimiser universe is unchanged) and warns about any trade-list ticker still
  without a price.
- Research page execute button (packet `62-execute-button`): it ran `run_execution.py` with
  no flags (help text, exit 0) and reported "Submitted N orders" with nothing sent. It now runs
  `--execute --date <latest rebalance>` for that date's PENDING rows only, and reports the exit
  code, stderr and the orders actually recorded. The executor skips an approval already sent
  for the same date, ticker and action (`already_submitted`); `run_execution.py` takes
  `cache/execution.lock`; research-page vetoes are keyed by ticker (they used the date).
- Short cover to zero (packet `61-short-cover-target-zero`): a held short whose target drops to
  0 now maps to COVER for the full quantity (it was HOLD, so a short leaving the target book
  was never covered); `generate_trades` refuses duplicate tickers in the current book.
- Credit-spread lookback (packet `59-credit-spread-lookback`): the FRED HY spread z-score
  uses a true 252 observations (it held about 205), and `credit_spread_sigma` is 2.0 (was 1.0,
  which fired tail-risk CAUTION on 25 of the 30 nights to 2026-11-04).
- Resized trade direction (packet `56-resize-trade-direction`): the earnings-blackout,
  tail-risk and breaker size-down resizes re-derive BUY / SELL / SHORT / COVER / HOLD from the new target, so a
  resize below current holdings trims instead of adding; the executor skips no-change rows
  and refuses a row whose action disagrees with its delta; rebalance targets are whole shares.
- Alpaca account read (packet `53-alpaca-null-daytrade-count`): `get_account` no longer
  reads the day-trade count, which Alpaca now returns as null; every `run_execution.py` mode,
  including the nightly Book sync, crashed on it.
- Betas (packet `52-betas`): each ticker's beta is estimated pairwise against SPY (other
  tickers' gaps no longer drop days) and Blume-shrunk towards 1; the optimiser's beta
  adjustment, which scaled the short book and then renormalised it back, now reweights within
  each book until net beta is within the limit; MVO covariance keeps days with gaps. Audit H3.
- Book targets (packet `51-book-targets`): long 0.80 / short 0.70 (net +0.10) instead of
  0.90 / 0.60 (+0.30, outside the pre-trade net limit); both optimisers take the targets from
  `portfolio/book_targets.py`, which checks them against every configured exposure bound.
  Audit H4.
- NAV from the broker (packet `50-nav-from-broker`): the nightly book sync records Alpaca
  account equity in `portfolio_nav`; the reporting step no longer overwrites it with config NAV
  plus unrealised P&L; circuit breakers use returns on the previous recorded NAV and drawdown
  from the recorded peak; sizing, pre-trade and stress tests use the recorded NAV; turnover
  comes from filled orders. Audit C11.
- Order handling (packet `49-order-handling`): the executor no longer polls and marks unfilled
  orders CANCELLED in the database while they stay live at Alpaca; queued DAY orders keep
  Alpaca's status and the next run's order sync records fills, final status and slippage;
  limits come from the score date's close; no duplicate order for a ticker with an open order
  (open orders listed at Alpaca's 500 maximum, failing closed); a run with no closes fails.
  Audit C12.
- Book of record (packet `44-book-of-record`): `portfolio_positions` is rebuilt from Alpaca
  each night (also in `--whatif`) and after execution, with signed shares and weights and a
  whole-book `portfolio_history` snapshot; rebalance and the executor no longer write
  positions; BRK-B is sent to Alpaca as BRK.B; pre-trade checks each trade against the whole
  proposed book and no longer compares a new ticker with itself. Audit C10 and H5.
- Conviction tilt (packet `48-short-conviction-tilt`): the short book's 1.5x and 1.25x
  multipliers go to the strongest shorts (lowest scores), not the weakest.
- Combined score (packet `43-combined-score-candidates`): direction is the Layer 2 direction,
  so only AI-reviewed candidates can be LONG or SHORT; within each side, quant and AI ranks are
  blended 60/40 and mapped onto the side's band (longs 80-100, shorts 0-20). Ends unreviewed
  names displacing reviewed ones (68 of 205 on 2026-10-23); audit C9.
- Factor monitor baseline (packet `46-factor-monitor-baseline`): no alerts without a long and a
  short book, and today's spread is z-scored against the book's own past spreads from
  `portfolio_history` instead of a universe top-half/bottom-half spread. Ends the eight
  meaningless MEDIUM alerts (|z| up to about 20,000) on every what-if nightly run.
- Fundamentals and value inputs (packet `42-fundamentals-value-inputs`): market cap now comes
  from Yahoo's `marketCap` (new `market_caps` table, every share class, one-day glitch guard),
  fixing BRK-B and CME. The value factor uses trailing-twelve-month flows from one consistent set
  of quarters, operating income as EBIT, and zero for an omitted dividend or buyback line. ROE
  is net income / equity (it was stored as the true value minus one), and negative equity with
  debt ranks as most leveraged. `run_data.py --recompute-ratios` rewrites stored ROE and
  debt/equity.
- Estimate revisions and forward yield (packet `41-estimate-trend-revisions`): both now come
  from Yahoo's `earningsTrend` consensus for the next fiscal year (`+1y`), stored nightly in a
  new `estimate_trends` table, instead of our own `forwardEps` snapshots. Revisions are percent
  changes against the same fiscal year's consensus 30, 60 and 90 days ago (no false revision
  at a fiscal-year roll-over, no 30-day warm-up); a current value more than 50% away from
  Yahoo's 7-days-ago value is treated as a glitch and replaced by it. The earnings calendar takes
  its dates from `.info` and its EPS estimate from the `earningsTrend` `0q` average, so the
  `.calendar` request is gone and Yahoo requests stay at about 1,006 a night.
- Yahoo snapshots (packet `40-snapshot-reliability`): short interest and estimates share one
  `.info` request per ticker per run; every Yahoo fetch retries with backoff (5 s, 15 s) and
  failed tickers get a second pass; each step logs its coverage and an ERROR below 95%; a failed
  earnings calendar fetch is no longer stored as "no dates"; a successful calendar fetch removes
  the ticker's superseded future dates; the 90-day estimate revision now works on Fridays
  (105-day estimates lookback; prior snapshot up to 7 days before each window's cutoff).
- Price history (packet `38-price-history-integrity`): a ticker's full history is re-downloaded
  when a split or dividend re-adjusts it or it has a missing date; the nightly run stores the
  day's close; all-null rows are no longer stored; `volume` is 64-bit; scoring stops when SPY
  has no bar for the score date; new `run_data.py --refresh-prices`.
- Insider transactions are stored only for the issuer they concern (a company's own trades in
  other issuers, e.g. Berkshire buying Lennar, no longer count as BRK-B insider trades); every
  transaction in a Form 4 is kept (unique key `(ticker, accession_no, txn_index)`, so an
  exercise and a sale of the same share count are both stored); CIKs come from SEC's
  `company_tickers.json` once per run instead of `browse-edgar` and stale stored URLs.
  `run_data.py --rebuild-insider` rebuilds insider rows and cluster flags from stored Form 4
  XML; `run_all.py --forms` passes form types to Layer 1 (packet `39-insider-issuer-integrity`).
- Insider analysis no longer re-runs nightly for unchanged Form 4 activity: cached on a hash
  of its transaction input instead of the score date (packet `37-insider-cache-key`).
- Risk factors found in 15 more 10-Ks (`Item 1.A`, `Item 1(a)`, "Part I" prefixes and bare "Risk
  Factors" headings); Ticker page AI scores shown to one decimal in the right colours; the report
  shows the risk score and marks the model's overall label as not scored (packet
  `33-risk-extraction-display`).
- AI analyzer inputs (packet `30-analyzer-input-fixes`): filing analyzer columns were
  mislabelled; risk analyzer now reads the 10-K's Item 1A section; affected cached results
  recomputed.
- Growth comparisons (growth factor, quality's margin trend, stored growth ratios) pick the
  earlier period by date, not row position (packet `25-date-based-growth`).
- Ticker valuation skips a newest quarter Yahoo hasn't filled in yet, so BAC and GS show
  P/E again (packet `24-valuation-ttm-empty-quarter`).
- Fundamentals (packet `23-fundamentals-integrity`): shares outstanding exclude treasury
  stock; statements matched by period, not position; periods stored as month-ends with
  duplicates merged; new `run_data.py --refresh-fundamentals`.
- 13F holdings matched by CUSIP before issuer name, so Alphabet's GOOG and GOOGL are booked
  separately (packet `22-cusip-first-resolution`).
- OpenFIGI 13F ticker resolution (packet `19-openfigi-resolution`): non-US issuers found via
  `ID_CINS`; US common stock only; non-S&P 500 holdings dropped; one lookup per identifier per
  run; new `run_data.py --refetch-13f`.
- 13F institutional holdings (packet `17-13f-ingestion-fixes`): values no longer 1000x too large;
  options and bonds excluded; rows per ticker summed; stored by quarter, not filing date, with
  amendments skipped; each fund compared with its own previous filing; infotables found via
  `index.json`, so Baupost and Berkshire load; Third Point and Appaloosa CIKs corrected. Rows
  stored under the old rules are removed and re-fetched on the next 13F run.
- LLM layer (packet `16-llm-review-findings`): permanent API errors are no longer retried; config
  overrides can't send a key to another provider's host; JARVIS streaming tolerates chunks with
  empty `choices`; BYOK upstream cost honours `is_byok`; provider values are case-insensitive.
- Lint passes on ruff 0.16.10: Markdown excluded from ruff, since 0.16 formats Markdown code
  blocks by default (packet `15-ruff-0-16`).
- `make sync` works again with pip 26.2: pip-tools raised to 7.6.2 and upgraded alongside
  pip (packet `11-pip-tools-compat`).
