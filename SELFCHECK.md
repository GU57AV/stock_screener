# Self-check: how the screens have done

Updated 2026-11-29 14:47 UTC. Back to the [overview](README.md). Past results, measured with known biases (below), say little about the future; use this to find which rules help and which don't, not to predict returns.

## Backtest

Every screen rerun as of each date below with only the filings due by then, then held 12 months (total return, dividends included). **Excess** = the pick list's average return minus the average stock screened that day (equal weight, over $250M; over $20M for net-nets; the average bank over $100M for banks). **Beat** = share of picks that did better than that average.

| Screen | Dates | Avg picks | Avg return | Avg excess | Dates ahead | Beat |
|---|---|---|---|---|---|---|
| Lynch | 9 | 100 | +9.7% | **+5.2%** | 7 of 9 | 56% |
| Buffett | 9 | 111 | +9.6% | **+5.1%** | 7 of 9 | 56% |
| Magic | 9 | 30 | +5.9% | **+1.4%** | 6 of 9 | 49% |
| Piotroski | 9 | 24 | +8.4% | **+3.9%** | 5 of 9 | 48% |
| Net-net | 6 | 2 | +16.3% | **-4.3%** | 1 of 6 | 32% |
| Bank | 9 | 16 | +13.5% | **+4.0%** | 5 of 9 | 50% |

By date (pick list's return / average stock's return):

| As of | Average stock | Lynch | Buffett | Magic | Piotroski | Net-net | Bank |
|---|---|---|---|---|---|---|---|
| 2021-06-30 | -25.1% | -9.5% (83) | -9.9% (96) | -16.6% (30) | +3.6% (14) |  | +5.0% (15) |
| 2021-12-31 | -22.4% | -11.7% (92) | -12.0% (87) | -11.3% (30) | -4.9% (20) |  | -6.5% (14) |
| 2022-06-30 | +8.6% | -0.4% (158) | +14.7% (128) | +14.1% (30) | +13.8% (46) | +45.6% (2) | -16.3% (19) |
| 2022-12-31 | +14.4% | +15.0% (114) | +22.0% (132) | +22.5% (30) | +12.1% (38) | +11.6% (3) | +5.5% (14) |
| 2023-06-30 | +5.7% | +22.7% (130) | +19.0% (122) | +8.7% (30) | +6.6% (16) |  | +13.2% (30) |
| 2023-12-31 | +10.3% | +20.6% (91) | +16.4% (109) | +15.7% (30) | -1.2% (16) | +13.5% (1) | +13.7% (17) |
| 2024-06-30 | +9.2% | +22.9% (104) | +18.8% (112) | +8.9% (30) | -6.5% (25) | +2.6% (4) | +30.1% (17) |
| 2024-12-31 | +8.1% | +10.2% (76) | +3.9% (100) | +4.7% (30) | +2.2% (26) | +2.3% (2) | +33.4% (6) |
| 2025-06-30 | +31.7% | +17.8% (54) | +13.1% (117) | +6.4% (30) | +49.9% (18) | +22.0% (3) | +43.0% (10) |

## Do the scores sort stocks the right way?

Average and median excess return by score, all dates pooled. A score that works rises from the top row to the bottom; one that's flat or backwards is a candidate for new weights.

**Lynch score (profitable companies)**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| 1–19 | 5282 | +1.2% | -1.5% |
| 20–39 | 5486 | +2.9% | +0.9% |
| 40–59 | 2283 | +4.5% | +1.4% |
| 60–79 | 1190 | +5.9% | +2.3% |
| 80–100 | 96 | +17.7% | +7.2% |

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
| under 0.5 | 1492 | +6.5% | +2.3% |
| 0.5–1 | 1591 | +4.2% | +0.5% |
| 1–1.5 | 1197 | +3.4% | +0.6% |
| 1.5–2.5 | 1425 | +1.7% | +0.1% |
| 2.5+ | 3049 | +2.0% | +0.8% |

**Officers and directors buying on the open market, last 12 months**

| Bucket | Stock-dates | Avg excess | Median excess |
|---|---|---|---|
| none | 15318 | -1.1% | -6.1% |
| 1 insider | 4715 | +1.7% | -2.8% |
| 2 insiders | 2182 | +3.8% | -2.1% |
| 3 or more | 3246 | +0.3% | -3.5% |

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

