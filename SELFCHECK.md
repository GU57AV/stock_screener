# Self-check: how the screens have done

Updated 2026-12-20 15:43 UTC. Back to the [overview](README.md). Past results, measured with known biases (below), say little about the future; use this to find which rules help and which don't, not to predict returns.

## Backtest

Every screen rerun as of each date below with only the filings due by then, then held 12 months (total return, dividends included). **Excess** = the pick list's average return minus the average stock screened that day (equal weight, over $250M; the average bank over $100M for banks). **Beat** = share of picks that did better than that average.

| Screen | Dates | Avg picks | Avg return | Avg excess | Dates ahead | Beat |
|---|---|---|---|---|---|---|
| Lynch | 9 | 102 | +12.6% | **+6.8%** | 7 of 9 | 55% |
| Buffett | 9 | 111 | +9.6% | **+3.8%** | 7 of 9 | 54% |
| Magic | 9 | 30 | +6.5% | **+0.7%** | 6 of 9 | 49% |
| Piotroski | 9 | 22 | +5.6% | **-0.1%** | 4 of 9 | 43% |
| Graham | 9 | 3 | +15.3% | **+9.6%** | 5 of 9 | 48% |
| Bank | 9 | 9 | +15.3% | **+5.9%** | 8 of 9 | 51% |

By date (pick list's return / average stock's return):

| As of | Average stock | Lynch | Buffett | Magic | Piotroski | Graham | Bank |
|---|---|---|---|---|---|---|---|
| 2021-06-30 | -24.0% | -8.0% (88) | -9.0% (93) | -14.0% (30) | -3.6% (15) | +23.9% (2) | +0.0% (6) |
| 2021-12-31 | -22.1% | -12.5% (95) | -12.7% (91) | -9.2% (30) | -10.7% (19) | -3.8% (1) | -5.9% (13) |
| 2022-06-30 | +9.3% | +3.7% (158) | +15.6% (125) | +14.5% (30) | +10.5% (43) | +36.0% (4) | -7.9% (11) |
| 2022-12-31 | +15.7% | +18.9% (119) | +25.9% (129) | +23.4% (30) | +12.0% (34) | +8.6% (4) | +7.8% (9) |
| 2023-06-30 | +6.4% | +21.1% (138) | +19.4% (123) | +6.6% (30) | +0.2% (14) | -23.5% (3) | +20.5% (18) |
| 2023-12-31 | +11.8% | +17.5% (93) | +13.6% (117) | +20.7% (30) | -1.1% (15) | -13.2% (3) | +21.0% (8) |
| 2024-06-30 | +9.7% | +17.2% (104) | +14.7% (106) | +8.8% (30) | -10.2% (20) | -9.1% (3) | +30.0% (9) |
| 2024-12-31 | +9.8% | +7.9% (78) | +2.9% (103) | +3.2% (30) | -3.1% (22) | +83.5% (1) | +27.1% (3) |
| 2025-06-30 | +35.1% | +47.2% (46) | +15.7% (113) | +4.1% (30) | +56.7% (17) | +35.6% (2) | +45.0% (7) |

## Do the scores sort stocks the right way?

Average and median excess return by score, all dates pooled. A score that works rises from the top row to the bottom; one that's flat or backwards is a candidate for new weights.

**Lynch score (profitable companies)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–19 | 4973 | +0.8% | -2.7% |
| 20–39 | 5121 | +1.7% | +0.3% |
| 40–59 | 2068 | +3.0% | -0.0% |
| 60–79 | 1099 | +5.7% | +2.1% |
| 80–100 | 90 | +12.6% | +4.0% |

**Buffett-Munger score (profitable companies)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–19 | 1638 | -1.0% | -4.9% |
| 20–39 | 3398 | +1.8% | -1.3% |
| 40–59 | 4965 | +1.5% | +0.2% |
| 60–79 | 2676 | +1.8% | -0.6% |
| 80–100 | 1261 | +3.9% | +0.9% |

**Piotroski F-score**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 0–3 | 3148 | +1.4% | -17.6% |
| 4–5 | 6530 | -0.3% | -7.2% |
| 6–7 | 6038 | +1.9% | -1.8% |
| 8–9 | 1442 | +2.1% | -3.9% |

**Magic Formula rank (lower is better)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–30 | 270 | +0.7% | -0.6% |
| 31–100 | 630 | +3.1% | +0.3% |
| 101–300 | 1800 | +2.8% | +0.2% |
| 301–1000 | 1519 | +3.7% | -1.3% |
| 1001+ | 0 |  |  |

**PEG (Lynch)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| under 0.5 | 1348 | +5.4% | +1.4% |
| 0.5–1 | 1442 | +3.4% | -0.1% |
| 1–1.5 | 1140 | +1.9% | -1.1% |
| 1.5–2.5 | 1400 | +0.4% | -1.4% |
| 2.5+ | 2913 | +1.4% | +0.3% |

**Officers and directors buying on the open market, last 12 months**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| none | 13700 | -0.7% | -5.9% |
| 1 insider | 4647 | +0.5% | -4.4% |
| 2 insiders | 2139 | +3.5% | -3.2% |
| 3 or more | 3233 | -0.1% | -4.3% |

**Altman Z (non-financials)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| distress (<1.81) | 4244 | +5.6% | -6.8% |
| grey | 2974 | +1.4% | -4.6% |
| safe (>2.99) | 8072 | -2.9% | -8.5% |

## Live record

Snapshots start with the first daily run; the first comparison appears after four weeks.

## Data coverage

Share of companies over $250M with each figure today. Low coverage means a screen silently skips companies; it's the first place to look when improving the data.

| Figure | Coverage |
|---|---|
| P/E (positive earnings) | 73% |
| Earnings growth | 62% |
| Debt reported | 67% |
| 5-year ROE | 90% |
| Owner earnings | 99% |
| Gross margin | 41% |
| Inventory growth | 46% |
| Piotroski F-score | 76% |
| Altman Z | 64% |
| Magic Formula inputs | 48% |

## Known biases

- **Survivorship.** Only companies listed today are in the backtest. Ones that went bust or were bought since are
  missing, which flatters net-nets and turnarounds most, and all screens somewhat.
- **Past market values** are today's scaled by the price change, ignoring shares issued or bought back since.
- **Restatements.** SEC frames keep the latest filed figure for each period, so later corrections can leak in. Filing
  dates are approximated by the deadlines (75 days after a fiscal year, 50 after a quarter).
- **Small sample.** A handful of six-month steps over one market cycle. Differences of a few percent are noise.

