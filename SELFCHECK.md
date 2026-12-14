# Self-check: how the screens have done

Updated 2026-12-14 01:21 UTC. Back to the [overview](README.md). Past results, measured with known biases (below), say little about the future; use this to find which rules help and which don't, not to predict returns.

## Backtest

Every screen rerun as of each date below with only the filings due by then, then held 12 months (total return, dividends included). **Excess** = the pick list's average return minus the average stock screened that day (equal weight, over $250M; the average bank over $100M for banks). **Beat** = share of picks that did better than that average.

| Screen | Dates | Avg picks | Avg return | Avg excess | Dates ahead | Beat |
|---|---|---|---|---|---|---|
| Lynch | 9 | 100 | +9.9% | **+5.2%** | 7 of 9 | 56% |
| Buffett | 9 | 112 | +9.5% | **+4.8%** | 7 of 9 | 55% |
| Magic | 9 | 30 | +6.4% | **+1.7%** | 5 of 9 | 49% |
| Piotroski | 9 | 25 | +7.9% | **+3.2%** | 5 of 9 | 48% |
| Graham | 9 | 4 | +23.3% | **+18.5%** | 8 of 9 | 61% |
| Bank | 9 | 8 | +14.6% | **+5.1%** | 8 of 9 | 50% |

By date (pick list's return / average stock's return):

| As of | Average stock | Lynch | Buffett | Magic | Piotroski | Graham | Bank |
|---|---|---|---|---|---|---|---|
| 2021-06-30 | -25.2% | -9.3% (84) | -9.9% (96) | -16.6% (30) | -4.4% (15) | +8.7% (3) | +1.3% (5) |
| 2021-12-31 | -22.4% | -11.5% (93) | -12.0% (87) | -9.4% (30) | -6.8% (21) | +13.0% (2) | -3.9% (10) |
| 2022-06-30 | +8.8% | +0.5% (155) | +14.6% (127) | +13.7% (30) | +13.4% (46) | +47.1% (3) | -8.2% (9) |
| 2022-12-31 | +14.8% | +15.6% (112) | +22.0% (132) | +23.8% (30) | +13.3% (37) | +21.3% (5) | +3.3% (6) |
| 2023-06-30 | +5.6% | +22.6% (132) | +18.6% (124) | +5.2% (30) | +7.7% (17) | +14.2% (5) | +18.2% (15) |
| 2023-12-31 | +10.7% | +19.8% (91) | +15.7% (110) | +19.8% (30) | +2.6% (17) | +9.2% (5) | +17.2% (7) |
| 2024-06-30 | +9.6% | +24.0% (104) | +19.2% (112) | +9.0% (30) | -3.8% (24) | +19.6% (4) | +30.0% (9) |
| 2024-12-31 | +8.5% | +10.2% (76) | +4.0% (100) | +4.7% (30) | +0.9% (27) | +35.4% (4) | +27.1% (3) |
| 2025-06-30 | +31.9% | +17.4% (53) | +13.6% (117) | +7.3% (30) | +47.8% (19) | +40.8% (4) | +46.2% (6) |

## Do the scores sort stocks the right way?

Average and median excess return by score, all dates pooled. A score that works rises from the top row to the bottom; one that's flat or backwards is a candidate for new weights.

**Lynch score (profitable companies)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–19 | 5269 | +1.1% | -1.5% |
| 20–39 | 5509 | +2.6% | +0.6% |
| 40–59 | 2246 | +4.6% | +1.3% |
| 60–79 | 1180 | +6.0% | +2.3% |
| 80–100 | 93 | +16.2% | +7.0% |

**Buffett-Munger score (profitable companies)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–19 | 1703 | -1.2% | -4.8% |
| 20–39 | 3755 | +2.8% | -0.3% |
| 40–59 | 5307 | +2.6% | +1.2% |
| 60–79 | 2886 | +3.0% | +0.2% |
| 80–100 | 1350 | +4.8% | +1.6% |

**Piotroski F-score**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 0–3 | 3437 | +0.5% | -17.3% |
| 4–5 | 7005 | -0.4% | -7.0% |
| 6–7 | 6547 | +2.8% | -1.1% |
| 8–9 | 1540 | +3.0% | -3.1% |

**Magic Formula rank (lower is better)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–30 | 270 | +1.7% | -0.3% |
| 31–100 | 630 | +5.2% | +2.4% |
| 101–300 | 1800 | +4.3% | +1.2% |
| 301–1000 | 1904 | +3.4% | -1.2% |
| 1001+ | 0 |  |  |

**PEG (Lynch)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| under 0.5 | 1469 | +6.7% | +2.2% |
| 0.5–1 | 1580 | +4.3% | +0.6% |
| 1–1.5 | 1199 | +3.1% | +0.4% |
| 1.5–2.5 | 1431 | +1.3% | -0.3% |
| 2.5+ | 3067 | +1.9% | +0.6% |

**Officers and directors buying on the open market, last 12 months**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| none | 15310 | -1.2% | -6.2% |
| 1 insider | 4707 | +1.8% | -3.0% |
| 2 insiders | 2183 | +3.9% | -2.1% |
| 3 or more | 3258 | +0.4% | -3.6% |

**Altman Z (non-financials)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| distress (<1.81) | 4704 | +6.1% | -6.0% |
| grey | 3187 | +1.8% | -4.8% |
| safe (>2.99) | 8762 | -3.1% | -8.4% |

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

