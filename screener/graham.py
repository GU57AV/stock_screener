"""Benjamin Graham's screen for the enterprising investor ("The Intelligent Investor", 4th ed. 1973, chapter 15).

Graham's criteria, applied to industrial companies:
1. Financial condition: current assets at least 1.5 times current liabilities, and debt not more than 110% of net
   current assets.
2. Earnings stability: no deficit in the last five years.
3. Dividend record: some current dividend.
4. Earnings growth: last year's earnings more than those of several years earlier (he compared 1971 with 1966).
5. Price: less than 120% of net tangible assets.

These are sound, profitable, dividend-paying companies bought near the value of their tangible assets: a margin of
safety in the balance sheet, without the struggling businesses that make up most net-nets.
"""
import datetime as dt

from . import quant
from .report import _link, _money, _name, _num, fmt_pct
from .screen import MIN_MCAP, _latest


def _val(frames, cik):
    v = _latest(frames, cik)
    return v["val"] if v else 0.0


def analyze(r, f):
    cik, Y = r["cik"], r["fiscal_year"]
    r["ntb"] = r["price_to_ntb"] = r["current_ratio"] = None
    if r["equity"]:
        combined, gw = _latest(f["intangibles_all"], cik), _latest(f["goodwill"], cik)
        if combined and (gw is None or combined["end"] >= gw["end"]):
            intangible = combined["val"]
        else:
            intangible = _val(f["goodwill"], cik) + _val(f["intangibles"], cik)
        ntb = r["equity"] - intangible - _val(f["preferred"], cik)
        if ntb > 0:
            r["ntb"] = ntb
            r["price_to_ntb"] = r["mcap"] / ntb
    ac, lc = quant._val(f["assets_current"], cik), quant._val(f["liab_current"], cik)
    if ac is not None and lc:
        r["current_ratio"] = ac / lc
    ni = {y: fr[cik]["val"] for y, fr in f["ni_annual"].items() if cik in fr}
    last5 = [ni.get(y) for y in range(Y - 4, Y + 1)]
    r["no_deficit_5y"] = all(v is not None and v > 0 for v in last5)
    base = ni.get(Y - 5, ni.get(Y - 4))
    r["earnings_up"] = base is not None and ni.get(Y, 0) > base
    return r


def problem(r):
    """The first of Graham's tests a company fails, or None."""
    if r["financial"] or r["reit"] or r["sector"] == "Utilities":
        return "not an industrial company"
    if "check data" in r["flags"]:
        return "check data"
    if r["current_ratio"] is None or r["current_ratio"] < 1.5:
        return "current ratio under 1.5"
    wc = r.get("working_capital")
    if wc is None or (r["debt"] or 0) > 1.1 * max(wc, 0):
        return "debt over 110% of net current assets"
    if not r["no_deficit_5y"]:
        return "a loss in the last five years"
    if r["yield"] <= 0:
        return "no current dividend"
    if not r["earnings_up"]:
        return "earnings not above five years ago"
    if r["price_to_ntb"] is None or r["price_to_ntb"] >= 1.2:
        return "price 120%+ of net tangible assets"
    return None


def pick(r):
    return r["mcap"] >= MIN_MCAP and problem(r) is None


def graham_page(allres, results, treasury, as_of=None):
    """GRAHAM.md: the enterprising-investor list, then net-nets for reference."""
    from .pages import _section, _table  # here, not at the top: pages imports this module
    from .quant_pages import _head
    as_of = as_of or dt.datetime.now(dt.timezone.utc)
    picks = sorted([r for r in results if pick(r)], key=lambda r: r["price_to_ntb"])
    # Pass everything except price, at up to 150% of net tangible assets: the waiting list.
    near = sorted([r for r in results if problem(r) == "price 120%+ of net tangible assets"
                   and r["price_to_ntb"] is not None and r["price_to_ntb"] < 1.5], key=lambda r: r["price_to_ntb"])
    cols = [
        ("Ticker", _link),
        ("Company", _name),
        ("Mkt cap", lambda r: _money(r["mcap"])),
        ("Price / net tangible assets", lambda r: _num(r["price_to_ntb"], 2)),
        ("Current ratio", lambda r: _num(r["current_ratio"], 1)),
        ("Debt / net current assets", lambda r: fmt_pct((r["debt"] or 0) / r["working_capital"])
         if r.get("working_capital") else ""),
        ("P/E", lambda r: _num(r["pe"])),
        ("Yield", lambda r: fmt_pct(r["yield"], 1)),
        ("Growth 5y", lambda r: fmt_pct(r["g5"])),
        ("Z", lambda r: _num(r["z"])),
        ("Sector", lambda r: r["sector"] or ""),
        ("Flags", lambda r: ", ".join(r["flags"])),
    ]
    nn_pool = [r for r in allres if r["price_to_ncav"] is not None and r["mcap"] >= quant.NETNET_MIN_MCAP]
    nn = sorted([r for r in nn_pool if quant.netnet_pick(r)], key=lambda r: r["price_to_ncav"])
    nn_cols = [
        ("Ticker", _link),
        ("Company", _name),
        ("Mkt cap", lambda r: _money(r["mcap"])),
        ("NCAV", lambda r: _money(r["ncav"])),
        ("Price/NCAV", lambda r: _num(r["price_to_ncav"], 2)),
        ("Profit (12m)", lambda r: _money(r["earnings"])),
        ("Z", lambda r: _num(r["z"])),
        ("Sector", lambda r: r["sector"] or ""),
        ("Flags", lambda r: ", ".join(r["flags"])),
    ]
    parts = _head("Benjamin Graham: the enterprising investor", results, treasury, as_of, len(picks),
                  "Graham's own screen for sound companies at a bargain price: strong balance sheet, steady and "
                  "growing earnings, a dividend, and a price close to the value of the tangible assets.")
    parts += [
        "Jump to: [Picks](#picks) · [Close](#close) · [Net-nets](#net-nets-for-reference) · "
        "[How it works](#how-it-works)",
        "",
        _section("Picks", "Industrial companies over $250M with current assets at least 1.5× current liabilities, "
                 "debt no more than 110% of net current assets, no loss in five years, a current dividend, earnings "
                 "above five years ago, and a price under 120% of net tangible assets (equity minus goodwill, other "
                 "intangibles and preferred stock).", picks, cols),
        _section("Close", "Pass every test except price, at 120–150% of net tangible assets.", near, cols, 30),
        "## Net-nets, for reference\n\nGraham's deepest bargains: companies priced at two thirds or less of current "
        "assets minus all liabilities. He bought them by the dozen, as a group, knowing several would fail; today "
        "they are mostly struggling small companies. The same checks as before apply (a year of losses subtracted, "
        "four years of reports, $10M+ of sales, debt within 110% of working capital, no China-based companies), "
        f"down to ${quant.NETNET_MIN_MCAP / 1e6:.0f}M market value. Not counted as picks in the overview.\n\n"
        + (_table(nn, nn_cols) if nn else "None today.") + "\n",
        GRAHAM_HOW,
    ]
    return "\n".join(parts) + "\n"


GRAHAM_HOW = """## How it works

| Column | Meaning |
|---|---|
| Price / net tangible assets | Market value ÷ (shareholders' equity − goodwill − other intangibles − preferred stock), latest quarter. Graham's limit: under 1.2 |
| Current ratio | Current assets ÷ current liabilities. At least 1.5 |
| Debt / net current assets | Long-term debt ÷ (current assets − current liabilities). At most 110% |
| Yield | Common dividends paid last fiscal year ÷ market value. Must be above zero |
| Growth 5y | Net income growth per year over five years. Last year's profit must beat the profit five years earlier |

Graham applied these to industrial companies, so banks, insurers, REITs and utilities are left out (banks have their
own page). He set no size limit; this list uses the same $250M floor as the other main screens. The tests come from
chapter 15 of the 1973 edition of *The Intelligent Investor*; his list for the defensive investor (chapter 14) adds
size and a 20-year dividend record, which SEC data can't reach back far enough to check.
"""
