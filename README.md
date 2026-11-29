# Curve Regime Desk

An interactive US Treasury curve **regime tracker and central-bank lab** built for fixed income & macro research. It classifies every trading day since 2000 into curve regimes (bull/bear steepener, bull/bear flattener, twist steepener/flattener, parallel shifts, range), then lets you test hypotheses about the Fed and the curve and turn them into sized trades.

**Live:** see the GitHub Pages link in the repo sidebar.

## What's inside

| Module | What it does |
|---|---|
| **Time machine** | Scrub or play through 26 years of daily data; regime ribbon overview; one-click jumps to Lehman, Taper Tantrum, COVID, SVB, the 2023 term-premium sell-off, the 2025 tariff shock… |
| **Regime engine** | Level/slope decomposition on any pair (2s10s, 3m10y, 2s30s, 5s30s, 2s5s, 10s30s), adjustable window, noise band and confirmation filter (no look-ahead). Quadrant chart with a 40-day trail and z-scored regime probabilities. |
| **Regime statistics** | Conditional forward returns with overlap-adjusted t-stats, a Markov transition matrix, average run length, and point-in-time mode. |
| **Change detection** | Regime-shift log plus two-sided CUSUM structural-break alerts on daily slope changes. |
| **PCA relative value** | Rolling 2-year PCA (level/slope/curvature), factor-decomposed moves in σ, and 3-factor residual rich/cheap screening by tenor. |
| **Analog engine** | Nearest historical analogs to today's 8-tenor move (or to your scenario) and what happened next. |
| **Central bank lab** | Taylor 1993 / balanced-approach / inertial rules with adjustable r\*, π\*, weights and smoothing, compared with EFFR and with market pricing (2Y − EFFR). FOMC calendar and a desk read. |
| **Fed watch** | Per-meeting FOMC decision and target-range probabilities from the T-bill curve, using the same binary-tree method as CME FedWatch, with an auto or manual bill–EFFR basis. Implied path vs. the Taylor rule, pricing history, and a box to enter CME FedWatch probabilities and flag model-vs-futures gaps. The FOMC calendar (with SEP meetings) is scraped from federalreserve.gov. |
| **Fed news** | Live feed of Fed policy releases, speeches, testimony and press releases, with search and filters, keyword hawk/dove tone on the full text, a speaker table, and a check of whether Fed-speak and market pricing diverge. |
| **Hypothesis engine** | Shock the Fed path, term premium, inflation expectations and growth; it projects the curve, classifies the resulting regime, and ranks trade expressions by P&L ÷ historical risk. |
| **Carry & roll-down** | 3-month carry plus roll by tenor, funded at EFFR, with carry/vol ratios. |
| **Risk** | Historical 10-day VaR/ES, regression β for level-neutral curve sizing, and stress replay of past crises on today's position. |
| **Backtester** | Rule-based strategies (regime × slope z-score × Fed cycle × inversion) with an in-sample/out-of-sample split at the cursor. |
| **Journal & memo** | Log hypotheses and have them marked to market and scored; generate a structured pitch memo. |

## Data
All data comes from FRED (no API key): H.15 constant-maturity Treasuries (1M–30Y), EFFR, 10Y TIPS real yield, 10Y breakeven, ICE BofA HY OAS, unemployment, core PCE, CPI and CBO NAIRU. Monthly macro data is lagged 45 days to respect release timing. The FOMC calendar and Fed news come from federalreserve.gov (calendar page and RSS feeds). A GitHub Action refreshes `data.js` twice every weekday.

```bash
python3 fetch_data.py                       # refresh data locally
python3 -m http.server 8000                 # then open http://localhost:8000
```

Keyboard: `Space` play/pause · `←/→` day · `Shift+←/→` month · `Home/End`.

*Research tool only — not investment advice. Backtests exclude carry, financing and transaction costs.*
