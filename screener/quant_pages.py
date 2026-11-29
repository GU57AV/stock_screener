"""MAGIC.md, PIOTROSKI.md and NETNETS.md."""
import datetime as dt

from . import quant
from .pages import _section, _updated
from .report import _link, _money, _name, _num, fmt_pct
from .screen import MIN_MCAP


def _head(title, results, treasury, as_of, n, extra):
    return [f"# {title}", "", _updated(results, treasury, as_of) + f" {n} picks. Back to the [overview](README.md). "
            "**A starting list for research, not advice.** " + extra, ""]


def magic_page(results, treasury, as_of=None):
    as_of = as_of or dt.datetime.now(dt.timezone.utc)
    ranked = quant.rank_magic(results)
    cols = [
        ("Rank", lambda r: str(r["mf_rank"])),
        ("Ticker", _link),
        ("Company", _name),
        ("Mkt cap", lambda r: _money(r["mcap"])),
        ("Earnings yield", lambda r: fmt_pct(r["mf_ey"], 1)),
        ("Return on capital", lambda r: fmt_pct(r["mf_roc"])),
        ("P/E", lambda r: _num(r["pe"])),
        ("Z", lambda r: _num(r["z"])),
        ("Sector", lambda r: r["sector"] or ""),
        ("Flags", lambda r: ", ".join(r["flags"])),
    ]
    parts = _head("Greenblatt Magic Formula", results, treasury, as_of, min(quant.MAGIC_TOP, len(ranked)),
                  "Greenblatt's method: buy 20–30 of the top names, a few at a time over the year, hold each about a "
                  "year, then replace it with whatever ranks highly then. The formula lags the market for years at a "
                  "stretch; it works only for people who stick with it.")
    parts += [
        _section(f"Top {quant.MAGIC_TOP}", f"Out of {len(ranked):,} companies over ${MIN_MCAP / 1e6:.0f}M with "
                 "operating profit in each of the last two fiscal years, no loss in the last 4–6 years, profit over the last "
                 "twelve months not down 15% or more "
                 "(no financials, utilities or REITs).", ranked, cols, quant.MAGIC_TOP),
        _section("Next 30", "Ranks 31–60, for when a top name drops out or fails your own checks.",
                 ranked[quant.MAGIC_TOP:quant.MAGIC_TOP + 30], cols),
        MAGIC_HOW,
    ]
    return "\n".join(parts) + "\n"


def piotroski_page(results, treasury, cutoff, as_of=None):
    as_of = as_of or dt.datetime.now(dt.timezone.utc)
    picks = sorted([r for r in results if quant.piotroski_pick(r, cutoff)],
                   key=lambda r: (-r["f_score"], -(r["book_to_price"] or 0)))
    nines = sorted([r for r in results if r["f_score"] == 9 and r["f_tests"] == 9 and not quant.piotroski_pick(r, cutoff)
                    and r["mcap"] >= MIN_MCAP and "check data" not in r["flags"]], key=lambda r: -(r["book_to_price"] or 0))
    cols = [
        ("Ticker", _link),
        ("Company", _name),
        ("F", lambda r: f"{r['f_score']}/{r['f_tests']}"),
        ("Failed", lambda r: ", ".join(r["f_failed"])),
        ("Book/price", lambda r: _num(r["book_to_price"], 2)),
        ("Mkt cap", lambda r: _money(r["mcap"])),
        ("P/E", lambda r: _num(r["pe"])),
        ("Z", lambda r: _num(r["z"])),
        ("Sector", lambda r: r["sector"] or ""),
        ("Flags", lambda r: ", ".join(r["flags"])),
    ]
    parts = _head("Piotroski F-score", results, treasury, as_of, len(picks),
                  "Piotroski's finding was that most cheap stocks are cheap for good reason, but the ones whose "
                  "accounts are improving on most fronts beat the rest by a wide margin.")
    parts += [
        _section("Picks", f"In the cheapest fifth by book value (book/price {cutoff:.2f} or more) with an F-score of "
                 "8 or 9. Out of the nine tests, F shows how many passed of those the company's filings allow.",
                 picks, cols),
        _section("Perfect 9, not cheap", "All nine tests passed but too expensive for Piotroski's screen. "
                 "Strong, improving accounts.", nines, cols, 30),
        PIOTROSKI_HOW,
    ]
    return "\n".join(parts) + "\n"


def netnet_page(allres, treasury, as_of=None):
    as_of = as_of or dt.datetime.now(dt.timezone.utc)
    pool = [r for r in allres if r["price_to_ncav"] is not None and not r["financial"]
            and r["mcap"] >= quant.NETNET_MIN_MCAP and "check data" not in r["flags"]]
    picks = sorted([r for r in pool if quant.netnet_pick(r)], key=lambda r: r["price_to_ncav"])
    near = sorted([r for r in pool if 2 / 3 < r["price_to_ncav"] <= 1], key=lambda r: r["price_to_ncav"])
    cols = [
        ("Ticker", _link),
        ("Company", _name),
        ("Mkt cap", lambda r: _money(r["mcap"])),
        ("NCAV", lambda r: _money(r["ncav"])),
        ("Price/NCAV", lambda r: _num(r["price_to_ncav"], 2)),
        ("Profit (12m)", lambda r: _money(r["earnings"])),
        ("Net cash", lambda r: _money(r["net_cash"])),
        ("Z", lambda r: _num(r["z"])),
        ("Sector", lambda r: r["sector"] or ""),
        ("Flags", lambda r: ", ".join(r["flags"])),
    ]
    parts = _head("Graham net-nets", allres, treasury, as_of, len(picks),
                  "Graham bought these by the dozen, never one alone: some go bust, but as a group they paid off. "
                  "Most are tiny, thinly traded and losing money; read the latest 10-Q for cash burn before anything "
                  "else.")
    parts += [
        _section("Picks", "Market value at most two thirds of net current asset value (current assets minus all "
                 f"liabilities). Down to ${quant.NETNET_MIN_MCAP / 1e6:.0f}M market value; no financials.", picks, cols),
        _section("Below NCAV", "Between two thirds and all of net current asset value.", near, cols, 40),
        NETNET_HOW,
    ]
    return "\n".join(parts) + "\n"


MAGIC_HOW = """## How it works

| Column | Meaning |
|---|---|
| Earnings yield | Operating profit (last fiscal year) ÷ enterprise value (market value + long-term debt − cash) |
| Return on capital | Operating profit ÷ (net working capital excluding cash + net property, plant and equipment) |
| Rank | Rank on earnings yield plus rank on return on capital, lowest total first |

Greenblatt used operating profit (EBIT) so that companies with different debt and tax are compared fairly, and left
out financials and utilities because their balance sheets don't fit. Known gaps: last fiscal year rather than the last
twelve months, so companies need two years of operating profit, no net loss in the last 4–6 years and recent profit
not falling 15%+ to qualify. Without these, one-off licensing deals and boom years fill the top ranks: in the
[self-check](SELFCHECK.md) backtest the steady-profit rule moved the top 30 from 3.2% a year behind the average stock
to 1.4% ahead. Short-term debt isn't added to enterprise value.
"""

PIOTROSKI_HOW = """## How it works

Nine tests, one point each, comparing the last fiscal year with the one before:

| Group | Test |
|---|---|
| Profitability | Return on assets positive · operating cash flow positive · return on assets higher than last year · cash flow above net income (earnings backed by cash) |
| Balance sheet | Long-term debt / assets lower · current ratio higher · no new shares (diluted share count up no more than 1%) |
| Efficiency | Gross margin higher · asset turnover (sales / assets) higher |

Return on assets and asset turnover use assets at the start of each year. A test is skipped when a filing lacks the
figure (often gross margin), and a score needs at least seven tests: F shows passed / tested. Financials are left out.
Piotroski's own screen took the cheapest fifth of the market by book to market, which is what Picks does.
"""

NETNET_HOW = """## How it works

| Column | Meaning |
|---|---|
| NCAV | Net current asset value: current assets − total liabilities, at the latest quarter. Total liabilities = assets − equity where a company doesn't report the total |
| Price/NCAV | Market value ÷ NCAV. Graham's buy point was 0.67 or less |
| Profit (12m) | Net income over the last twelve months (last fiscal year if the quarters don't line up) |

Graham valued inventory and receivables at face value here and still demanded a third off; current assets can be
worth much less in a liquidation. Companies whose figures are in another currency tagged as dollars can show up as
false net-nets; the "check data" filter catches only the profitable ones, so check the filing's currency.
"""
