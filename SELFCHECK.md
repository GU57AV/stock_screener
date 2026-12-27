# Self-check: how the screens have done

Updated 2026-12-27 16:40 UTC. Back to the [overview](README.md). Past results, measured with known biases (below), say little about the future; use this to find which rules help and which don't, not to predict returns.

## Backtest

Every screen rerun as of each date below with only the filings due by then, then held 12 months (total return, dividends included). **Excess** = the pick list's average return minus the average stock screened that day (equal weight, over $250M; the average bank over $100M for banks). **Beat** = share of picks that did better than that average.

| Screen | Dates | Avg picks | Avg return | Avg excess | Dates ahead | Beat |
|---|---|---|---|---|---|---|
| Lynch | 9 | 102 | +12.6% | **+6.9%** | 7 of 9 | 55% |
| Buffett | 9 | 111 | +9.7% | **+4.0%** | 7 of 9 | 54% |
| Magic | 9 | 30 | +6.8% | **+1.1%** | 6 of 9 | 49% |
| Piotroski | 9 | 21 | +7.1% | **+1.4%** | 4 of 9 | 44% |
| Graham | 9 | 2 | +23.5% | **+17.7%** | 7 of 9 | 57% |
| Bank | 9 | 8 | +15.8% | **+6.4%** | 8 of 9 | 53% |

By date (pick list's return / average stock's return):

| As of | Average stock | Lynch | Buffett | Magic | Piotroski | Graham | Bank |
|---|---|---|---|---|---|---|---|
| 2021-06-30 | -23.9% | -8.9% (84) | -9.2% (93) | -14.6% (30) | -4.8% (13) | +8.7% (3) | +0.0% (6) |
| 2021-12-31 | -22.1% | -12.5% (95) | -12.9% (88) | -10.7% (30) | -10.7% (19) | +13.0% (2) | -3.9% (10) |
| 2022-06-30 | +9.3% | +4.3% (158) | +15.6% (125) | +14.2% (30) | +14.1% (44) | +47.1% (3) | -6.8% (10) |
| 2022-12-31 | +15.8% | +19.0% (120) | +25.8% (130) | +26.0% (30) | +9.9% (35) | +34.0% (4) | +9.9% (8) |
| 2023-06-30 | +6.7% | +21.0% (138) | +19.1% (123) | +8.3% (30) | -2.7% (13) | +9.1% (3) | +18.2% (15) |
| 2023-12-31 | +11.8% | +17.9% (97) | +13.4% (117) | +20.7% (30) | -1.2% (16) | -23.8% (2) | +21.3% (6) |
| 2024-06-30 | +9.7% | +17.5% (102) | +15.4% (109) | +8.8% (30) | -7.8% (18) | +4.2% (2) | +30.0% (9) |
| 2024-12-31 | +9.9% | +7.8% (77) | +4.1% (101) | +7.0% (30) | -0.2% (22) | +83.5% (1) | +27.1% (3) |
| 2025-06-30 | +34.6% | +47.4% (47) | +15.9% (112) | +1.5% (30) | +67.7% (13) | +35.6% (2) | +46.2% (6) |

## Do the scores sort stocks the right way?

Average and median excess return by score, all dates pooled. A score that works rises from the top row to the bottom; one that's flat or backwards is a candidate for new weights.

**Lynch score (profitable companies)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–19 | 4952 | +0.9% | -2.6% |
| 20–39 | 5137 | +1.8% | +0.4% |
| 40–59 | 2076 | +3.3% | +0.2% |
| 60–79 | 1090 | +5.5% | +1.9% |
| 80–100 | 87 | +14.7% | +5.7% |

**Buffett-Munger score (profitable companies)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–19 | 1622 | -1.2% | -4.5% |
| 20–39 | 3376 | +1.8% | -1.4% |
| 40–59 | 4971 | +1.8% | +0.4% |
| 60–79 | 2701 | +1.7% | -0.7% |
| 80–100 | 1253 | +4.0% | +1.0% |

**Piotroski F-score**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 0–3 | 3145 | +1.0% | -17.8% |
| 4–5 | 6495 | -0.2% | -7.1% |
| 6–7 | 6014 | +2.1% | -1.7% |
| 8–9 | 1441 | +1.9% | -3.9% |

**Magic Formula rank (lower is better)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–30 | 270 | +1.1% | -0.8% |
| 31–100 | 630 | +4.3% | +0.9% |
| 101–300 | 1800 | +2.8% | +0.3% |
| 301–1000 | 1512 | +3.4% | -1.3% |
| 1001+ | 0 |  |  |

**PEG (Lynch)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| under 0.5 | 1335 | +5.7% | +1.4% |
| 0.5–1 | 1476 | +3.4% | -0.2% |
| 1–1.5 | 1145 | +2.3% | -0.6% |
| 1.5–2.5 | 1360 | +0.4% | -1.2% |
| 2.5+ | 2922 | +1.2% | +0.1% |

**Officers and directors buying on the open market, last 12 months**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| none | 13675 | -0.7% | -5.9% |
| 1 insider | 4611 | +0.6% | -4.3% |
| 2 insiders | 2133 | +3.1% | -3.3% |
| 3 or more | 3221 | -0.0% | -4.3% |

**Altman Z (non-financials)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| distress (<1.81) | 4238 | +6.1% | -6.5% |
| grey | 2990 | +1.6% | -5.0% |
| safe (>2.99) | 7981 | -3.2% | -8.5% |

## Live record

Change in market value since each weekly snapshot (price only, no dividends), pick list vs. all companies over $250M. Companies that have since delisted are left out (count in the last column).

| Snapshot | All companies | Lynch | Buffett | Magic | Piotroski | Graham | Bank | Gone |
|---|---|---|---|---|---|---|---|---|
| 2026-11-28 | +74.7% | -4.5% (77) | -2.3% (155) | -0.4% (28) | -2.9% (23) |  |  | 404 |

## Data coverage

Share of companies over $250M with each figure today. Low coverage means a screen silently skips companies; it's the first place to look when improving the data.

| Figure | Coverage |
|---|---|
| P/E (positive earnings) | 73% |
| Earnings growth | 62% |
| Debt reported | 67% |
| 5-year ROE | 89% |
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

