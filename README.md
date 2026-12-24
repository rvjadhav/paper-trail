# Paper Trail

Institutional-grade SEC Form `13F-HR`, `13F-HR/A`, `13D`/`13G`, and XBRL intelligence platform for **concentrated, technology-focused investment managers** — engineered to turn delayed public filings into disciplined buy/sell signals and custom tech portfolios.

## Key Features

- **High-Upside Buy & Sell Trade Desk (`Trade Ideas`, Default Landing View):**
  - Synthesizes **Elite-50 13F accumulation/exits**, live **Form 4 open-market insider buys & discretionary sells**, **Schedule 13D activist catalysts**, **SEC XBRL growth/FCF quality**, **GARP valuation multiples** (`P/S`, `P/FCF`, Rule of 40), and strictly point-in-time **Relative Strength vs. QQQ (`3M/6M RS`) & 50/200-DMA Trend Structure**.
  - Provides **Quantified Trade Setups** on every Buy & Sell idea (Ideal Entry Zone, ATR/support Invalidation Stop, Estimated 12M Asymmetric Upside Band, Risk/Reward Ratio `R:R`, and explicit Sell Exit Category) plus one-click presets (*Emerging `<$30B`*, *Dual-Conviction*, *Pullback Value*, *GARP Value*, *RS Leaders*).
  - Displays a **Verified 45-Day Lag Out-of-Sample Signal Proof** panel (`pipeline/signal_backtest.py`) measuring real historical `3M / 6M / 12M` forward returns vs. `QQQ`, Hit Rate, Top-Quartile Upside, and Buy–Sell Long/Short Spread across 5 signal cohorts.
- **Skill-Ranked Cohort & Anti-SPV Tiering (`Ranking`):**
  - Scans **100% of SEC Form 13F institutional managers** (~11,400+ CIKs) directly from SEC Bulk Data Sets + post-bulk `master.idx` submissions.
  - Separates ultra-concentrated single-stock SPVs (`Excluded SPVs`) from diversified managers, ranking eligible funds by **Composite Skill Score (0–100)**: `40% Information Ratio vs. QQQ` + `30% Batting Average` + `30% Sortino Ratio` (using trailing 13-week T-Bill yields via `^IRX`).
  - Defaults to the **45-Day Filing-Lag** lens (respecting `13F-HR/A` confidential-treatment amendments without look-ahead bias) with a toggle to Quarter-End attribution, plus **Elite 50**, **Top 100**, **All Eligible**, and **Excluded SPVs** cohort views.
- **13F Signal Screener & Top Consensus (`Holdings`):**
  - Unified Actionability Matrix (canonical Python-emitted pillars + Form 4/13D catalyst & GARP valuation overlays) plus **Top 30 Consensus**, **Cluster Initiations**, **High-Conviction Adds**, **Smart-Money Exits**, and **Contrarian Specialist Bets**.
  - Filter across **Market-Cap Tiers** (`Mega >$200B`, `Large $30B-$200B`, `Emerging <$30B`) and **Quarter-VWAP Entry Zones** (`Discount / Near Q-Avg`, `Extended`, `Chasing +30%+`).
- **Stock Dossier Drawer (Click any Stock Anywhere):**
  - **Quantified Trade Setup, GARP Valuation & Technicals:** Entry Zone, Stop/Invalidation, Est. 12M Upside & R:R, `P/S`, `P/FCF`, Rule of 40, `3M/6M RS vs. QQQ`, and `200-DMA` structure.
  - **Est. Quarter VWAP Cost-Basis Gauge:** Compares current market price against the prior filing quarter's volume-weighted close, low, and high to distinguish discounted entries from chased breakouts.
  - **SEC EDGAR XBRL Fundamentals:** TTM Revenue, YoY Revenue Growth, Operating Margin, FCF Margin, R&D Intensity, Share Dilution, and Market Cap Tier directly from SEC `companyfacts`.
  - **Complete Institutional Holder & Flow Ledger:** Filter holders between All vs. Elite 50, inspect recent QoQ moves (including full exits), and jump to mid-quarter `13D`/`13G` stakes & Form 4 insider transactions.
- **Interactive Portfolio Builder & Rebalance Calculator (`Ideal Portfolio`):**
  - Dynamically constructs a 100%-invested portfolio from the Elite-50 Top-80 candidate pool with user-selectable **Market-Cap Universe**, **Balanced Compounder vs. High-Upside Growth** risk style (with specialist breadth normalization, Distribution Warning exclusion, GARP & RS overlays), **Core Compounder vs. Fresh Inflection** signal emphasis, **Portfolio Size** (`20 / 30 / 40`), **Single-Stock Cap** (`5% / 8% / 10%`), and **Sub-Sector Cap** (`No Cap / 35% / 30% / 25%`), persisted via localStorage presets.
  - Built-in **Portfolio Rebalance Calculator** converts your pasted holdings (`$` or `%`) into exact `BUY / ADD / TRIM / EXIT / HOLD` share trades and CSV export.
  - Survivorship-free out-of-sample quarterly backtest vs. `QQQ`, `XLK`, and `SPY`.
- **Quarterly Updates & Live 13D/13G Alerts (`Updates`):**
  - Tracks live mid-quarter **Schedule 13D / 13G** activist and ≥5% filings and **Form 4 Dual-Conviction Convergence** across Elite-50 managers alongside full `13F-HR` & `13F-HR/A` quarter-over-quarter diffs.

## Sharded Data Architecture & Automated Cron

- `pipeline/`: Modular Python SEC EDGAR pipeline (`build_data.py`, `trade_signals.py`, `signal_backtest.py`, `enrichment.py`, `sec_bulk.py`, `security_resolver.py`, `validate_dataset.py`).
- `public/data/`: Emits lazy-loaded content-hashed static JSON files (`manifest.json`, `bootstrap.json`, `screener.json`, `updates_feed.json`, `stocks_search.json`, `summary.json`, `funds_{0..f}.json`, `stocks_{0..7}.json`).
- `.github/workflows/quarterly-13f-update.yml`:
  - **Daily Weekday Post-Market Refresh:** Runs `Mon–Fri` at `22:30 UTC` (5:30 PM ET) for live market prices, RS/technicals, entry/stop levels, Form 4 insider clusters, and 13D/13G alerts.
  - **Peak 45-Day 13F Deadlines (Feb/May/Aug/Nov 11–19):** Additional `05:15 UTC` catch-up run.
  - **Weekly Full Refresh:** Runs every Saturday at `06:15 UTC` for amendments, XBRL fundamentals, and full dataset validation.

## Local Development

```bash
# 1. Refresh data from SEC EDGAR, OpenFIGI & Yahoo Finance
pip install -r pipeline/requirements.txt
python3 -u pipeline/build_data.py

# 2. Lint, typecheck & run frontend locally
npm install
npm run lint
npm run build
npm run dev
```
