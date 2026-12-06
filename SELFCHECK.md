# Self-check: how the screens have done

Updated 2026-12-06 18:16 UTC. Back to the [overview](README.md). Past results, measured with known biases (below), say little about the future; use this to find which rules help and which don't, not to predict returns.

## Backtest

Every screen rerun as of each date below with only the filings due by then, then held 12 months (total return, dividends included). **Excess** = the pick list's average return minus the average stock screened that day (equal weight, over $250M; the average bank over $100M for banks). **Beat** = share of picks that did better than that average.

| Screen | Dates | Avg picks | Avg return | Avg excess | Dates ahead | Beat |
|---|---|---|---|---|---|---|
| Lynch | 9 | 100 | +9.9% | **+5.5%** | 7 of 9 | 57% |
| Buffett | 9 | 112 | +9.3% | **+4.9%** | 7 of 9 | 55% |
| Magic | 9 | 30 | +6.8% | **+2.4%** | 7 of 9 | 51% |
| Piotroski | 9 | 24 | +7.4% | **+3.0%** | 6 of 9 | 47% |
| Graham | 9 | 3 | +18.2% | **+13.8%** | 7 of 9 | 55% |
| Bank | 9 | 8 | +15.3% | **+5.9%** | 8 of 9 | 51% |

By date (pick list's return / average stock's return):

| As of | Average stock | Lynch | Buffett | Magic | Piotroski | Graham | Bank |
|---|---|---|---|---|---|---|---|
| 2021-06-30 | -25.4% | -9.4% (84) | -9.6% (98) | -15.7% (30) | -4.4% (15) | +23.9% (2) | +0.0% (6) |
| 2021-12-31 | -22.7% | -11.5% (93) | -11.8% (88) | -8.3% (30) | -4.9% (20) | -3.8% (1) | -3.9% (10) |
| 2022-06-30 | +8.4% | +0.1% (156) | +14.6% (127) | +14.8% (30) | +11.8% (46) | +47.1% (3) | -6.8% (10) |
| 2022-12-31 | +14.4% | +15.1% (113) | +21.9% (133) | +23.8% (30) | +17.2% (39) | +21.3% (3) | +9.9% (8) |
| 2023-06-30 | +5.2% | +22.7% (130) | +19.6% (121) | +5.8% (30) | +6.0% (15) | -15.1% (3) | +18.2% (15) |
| 2023-12-31 | +10.5% | +20.6% (90) | +15.6% (111) | +20.1% (30) | -1.2% (16) | -5.3% (4) | +17.2% (7) |
| 2024-06-30 | +9.3% | +23.8% (105) | +17.8% (111) | +10.5% (30) | -5.8% (24) | +19.6% (4) | +30.0% (9) |
| 2024-12-31 | +8.3% | +9.6% (76) | +3.0% (99) | +3.8% (30) | -1.4% (25) | +35.4% (4) | +27.1% (3) |
| 2025-06-30 | +31.8% | +18.4% (51) | +12.6% (118) | +6.4% (30) | +49.2% (20) | +40.8% (4) | +46.2% (6) |

## Do the scores sort stocks the right way?

Average and median excess return by score, all dates pooled. A score that works rises from the top row to the bottom; one that's flat or backwards is a candidate for new weights.

**Lynch score (profitable companies)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–19 | 5280 | +1.1% | -1.5% |
| 20–39 | 5497 | +2.9% | +1.0% |
| 40–59 | 2235 | +4.5% | +1.4% |
| 60–79 | 1175 | +6.4% | +2.7% |
| 80–100 | 91 | +16.5% | +7.3% |

**Buffett-Munger score (profitable companies)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–19 | 1724 | -0.9% | -4.8% |
| 20–39 | 3764 | +2.9% | +0.1% |
| 40–59 | 5276 | +2.7% | +1.3% |
| 60–79 | 2885 | +3.3% | +0.6% |
| 80–100 | 1343 | +4.8% | +1.6% |

**Piotroski F-score**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 0–3 | 3459 | +0.5% | -17.5% |
| 4–5 | 7049 | -0.4% | -7.0% |
| 6–7 | 6540 | +2.9% | -0.8% |
| 8–9 | 1541 | +3.2% | -2.8% |

**Magic Formula rank (lower is better)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–30 | 270 | +2.4% | +0.6% |
| 31–100 | 630 | +5.1% | +2.2% |
| 101–300 | 1800 | +4.3% | +1.4% |
| 301–1000 | 1900 | +4.1% | -0.8% |
| 1001+ | 0 |  |  |

**PEG (Lynch)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| under 0.5 | 1454 | +6.3% | +2.5% |
| 0.5–1 | 1563 | +4.6% | +0.9% |
| 1–1.5 | 1204 | +3.1% | +0.3% |
| 1.5–2.5 | 1431 | +2.1% | -0.0% |
| 2.5+ | 3076 | +2.2% | +1.0% |

**Officers and directors buying on the open market, last 12 months**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| none | 15372 | -1.2% | -6.1% |
| 1 insider | 4740 | +1.8% | -3.0% |
| 2 insiders | 2194 | +3.7% | -2.1% |
| 3 or more | 3278 | +0.5% | -3.8% |

**Altman Z (non-financials)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| distress (<1.81) | 4734 | +6.3% | -6.0% |
| grey | 3200 | +1.7% | -4.7% |
| safe (>2.99) | 8790 | -2.9% | -8.2% |

## Live record

Snapshots start with the first daily run; the first comparison appears after four weeks.

## Data coverage

Share of companies over $250M with each figure today. Low coverage means a screen silently skips companies; it's the first place to look when improving the data.

| Figure | Coverage |
|---|---|
| P/E (positive earnings) | 73% |
| Earnings growth | 61% |
| Debt reported | 64% |
| 5-year ROE | 90% |
| Owner earnings | 100% |
| Gross margin | 42% |
| Inventory growth | 45% |
| Piotroski F-score | 77% |
| Altman Z | 66% |
| Magic Formula inputs | 50% |

## Known biases

- **Survivorship.** Only companies listed today are in the backtest. Ones that went bust or were bought since are
  missing, which flatters net-nets and turnarounds most, and all screens somewhat.
- **Past market values** are today's scaled by the price change, ignoring shares issued or bought back since.
- **Restatements.** SEC frames keep the latest filed figure for each period, so later corrections can leak in. Filing
  dates are approximated by the deadlines (75 days after a fiscal year, 50 after a quarter).
- **Small sample.** A handful of six-month steps over one market cycle. Differences of a few percent are noise.

