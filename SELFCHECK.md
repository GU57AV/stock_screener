# Self-check: how the screens have done

Updated 2026-11-29 13:30 UTC. Back to the [overview](README.md). Past results, measured with known biases (below), say little about the future; use this to find which rules help and which don't, not to predict returns.

## Backtest

Every screen rerun as of each date below with only the filings due by then, then held 12 months (total return, dividends included). **Excess** = the pick list's average return minus the average stock screened that day (equal weight, over $250M; over $20M for net-nets). **Beat** = share of picks that did better than that average.

| Screen | Dates | Avg picks | Avg return | Avg excess | Dates ahead | Beat |
|---|---|---|---|---|---|---|
| Lynch | 9 | 104 | +10.3% | **+5.8%** | 7 of 9 | 57% |
| Buffett | 9 | 146 | +11.0% | **+6.5%** | 7 of 9 | 56% |
| Magic | 9 | 30 | +5.9% | **+1.4%** | 6 of 9 | 49% |
| Piotroski | 9 | 24 | +8.4% | **+3.9%** | 5 of 9 | 48% |
| Net-net | 9 | 19 | +32.4% | **+22.9%** | 6 of 9 | 42% |

By date (pick list's return / average stock's return):

| As of | Average stock | Lynch | Buffett | Magic | Piotroski | Net-net |
|---|---|---|---|---|---|---|
| 2021-06-30 | -25.1% | -9.3% (91) | -9.2% (116) | -16.6% (30) | +3.6% (14) | -38.6% (2) |
| 2021-12-31 | -22.4% | -10.4% (96) | -11.4% (116) | -11.3% (30) | -4.9% (20) | +47.9% (7) |
| 2022-06-30 | +8.6% | +0.2% (163) | +19.3% (172) | +14.1% (30) | +13.8% (46) | +20.2% (15) |
| 2022-12-31 | +14.4% | +15.0% (115) | +25.5% (170) | +22.5% (30) | +12.1% (38) | +7.6% (24) |
| 2023-06-30 | +5.7% | +21.6% (133) | +18.9% (158) | +8.7% (30) | +6.6% (16) | -2.2% (15) |
| 2023-12-31 | +10.3% | +21.7% (94) | +14.7% (156) | +15.7% (30) | -1.2% (16) | +19.6% (28) |
| 2024-06-30 | +9.2% | +26.0% (103) | +16.0% (145) | +8.9% (30) | -6.5% (25) | +87.6% (23) |
| 2024-12-31 | +8.1% | +10.6% (79) | +4.7% (131) | +4.7% (30) | +2.2% (26) | +40.2% (27) |
| 2025-06-30 | +31.7% | +17.3% (59) | +20.2% (149) | +6.4% (30) | +49.9% (18) | +109.6% (33) |

## Do the scores sort stocks the right way?

Average and median excess return by score, all dates pooled. A score that works rises from the top row to the bottom; one that's flat or backwards is a candidate for new weights.

**Lynch score (profitable companies)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–19 | 5166 | +1.2% | -1.7% |
| 20–39 | 5406 | +2.7% | +0.9% |
| 40–59 | 2466 | +4.7% | +1.6% |
| 60–79 | 1211 | +7.1% | +3.3% |
| 80–100 | 82 | +8.8% | +1.9% |

**Buffett-Munger score (profitable companies)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–19 | 1706 | -1.8% | -4.8% |
| 20–39 | 3782 | +2.9% | +0.1% |
| 40–59 | 5302 | +2.8% | +1.4% |
| 60–79 | 2901 | +3.0% | +0.3% |
| 80–100 | 1347 | +5.0% | +1.8% |

**Piotroski F-score**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 0–3 | 3407 | +0.9% | -17.1% |
| 4–5 | 6997 | -0.4% | -6.9% |
| 6–7 | 6559 | +2.8% | -0.8% |
| 8–9 | 1533 | +3.4% | -2.7% |

**Magic Formula rank (lower is better)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–30 | 270 | +1.4% | -0.2% |
| 31–100 | 630 | +5.1% | +2.4% |
| 101–300 | 1800 | +4.4% | +1.3% |
| 301–1000 | 1921 | +3.6% | -0.9% |
| 1001+ | 0 |  |  |

**PEG (Lynch)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| under 0.5 | 1955 | +6.2% | +2.2% |
| 0.5–1 | 1640 | +4.4% | +1.1% |
| 1–1.5 | 1105 | +2.6% | +0.1% |
| 1.5–2.5 | 1297 | +1.8% | +0.7% |
| 2.5+ | 2869 | +1.6% | +0.7% |

**Altman Z (non-financials)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| distress (<1.81) | 4742 | +6.4% | -5.8% |
| grey | 3209 | +1.6% | -4.7% |
| safe (>2.99) | 8665 | -2.8% | -8.1% |

## Live record

Snapshots start with the first daily run; the first comparison appears after four weeks.

## Data coverage

Share of companies over $250M with each figure today. Low coverage means a screen silently skips companies; it's the first place to look when improving the data.

| Figure | Coverage |
|---|---|
| P/E (positive earnings) | 73% |
| Earnings growth | 62% |
| Debt reported | 65% |
| 5-year ROE | 90% |
| Owner earnings | 100% |
| Gross margin | 41% |
| Inventory growth | 45% |
| Piotroski F-score | 77% |
| Altman Z | 65% |
| Magic Formula inputs | 50% |

## Known biases

- **Survivorship.** Only companies listed today are in the backtest. Ones that went bust or were bought since are
  missing, which flatters net-nets and turnarounds most, and all screens somewhat.
- **Past market values** are today's scaled by the price change, ignoring shares issued or bought back since.
- **Restatements.** SEC frames keep the latest filed figure for each period, so later corrections can leak in. Filing
  dates are approximated by the deadlines (75 days after a fiscal year, 50 after a quarter).
- **Small sample.** A handful of six-month steps over one market cycle. Differences of a few percent are noise.

