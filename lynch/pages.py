"""The Buffett-Munger page (BUFFETT.md) and the overview with companies that do well on both screens (README.md)."""
import datetime as dt

from . import buffett, screen
from .report import _link, _money, _name, _num, fmt_pct
from .screen import MIN_MCAP


def _table(rows, cols):
    lines = ["| " + " | ".join(c[0] for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    lines += ["| " + " | ".join(c[1](r) for c in cols) + " |" for r in rows]
    return "\n".join(lines)


def _section(title, blurb, rows, cols, n=None):
    rows = rows[:n] if n else rows
    body = _table(rows, cols) if rows else "None today."
    return f"## {title}\n\n{blurb}\n\n{body}\n"


def _returns(r):
    if r["roe_avg"] is not None:
        return fmt_pct(r["roe_avg"])
    if r["negative_equity"] and r["roc"] is not None:
        return fmt_pct(r["roc"]) + "ᶜ"
    return ""


def _debt_years(r):
    if r["financial"] or r["debt_years"] is None:
        return ""
    return _num(r["debt_years"]) if r["debt_known"] else "0?"


BM_COLS = [
    ("Ticker", _link),
    ("Company", _name),
    ("Score", lambda r: str(r["bm_score"])),
    ("Mkt cap", lambda r: _money(r["mcap"])),
    ("ROE 5y", _returns),
    ("ROE low", lambda r: fmt_pct(r["roe_min"])),
    ("Growth 5y", lambda r: fmt_pct(r["g5"])),
    ("Cash/profit", lambda r: "" if r["financial"] else fmt_pct(r["fcf_conversion"])),
    ("Capex/cash", lambda r: "" if r["financial"] else fmt_pct(r["capex_ratio"])),
    ("Debt yrs", _debt_years),
    ("Gross mgn", lambda r: fmt_pct(r["gross_margin"])),
    ("P/E", lambda r: _num(r["pe"])),
    ("Owner yield", lambda r: "" if r["financial"] else fmt_pct(r["oe_yield"], 1)),
    ("Lynch type", lambda r: r["category"]),
]

BOTH_COLS = [
    ("Ticker", _link),
    ("Company", _name),
    ("Lynch", lambda r: str(r["score"])),
    ("Buffett", lambda r: str(r["bm_score"])),
    ("Mkt cap", lambda r: _money(r["mcap"])),
    ("P/E", lambda r: _num(r["pe"])),
    ("Growth", lambda r: fmt_pct(r["growth"])),
    ("PEG", lambda r: _num(r["peg"], 2)),
    ("ROE 5y", _returns),
    ("Owner yield", lambda r: "" if r["financial"] else fmt_pct(r["oe_yield"], 1)),
    ("Sector", lambda r: r["sector"] or ""),
    ("Flags", lambda r: ", ".join(r["flags"])),
]


def lynch_pick(r):
    return screen.is_pick(r) or screen.is_pick(r, financials=True)


def both_rank(r):
    """Sort by the weaker of the two scores, then the stronger: a company has to satisfy both investors."""
    return (-min(r["score"], r["bm_score"]), -max(r["score"], r["bm_score"]))


def _updated(results, treasury, as_of):
    t, t_date = treasury
    when = f"from {t_date}" if t_date != "fallback" else "fallback value, Treasury site didn't answer"
    return (f"Updated {as_of:%Y-%m-%d %H:%M} UTC from SEC EDGAR filings and Nasdaq closing prices. "
            f"{len(results):,} US-listed companies over ${MIN_MCAP / 1e6:.0f}M screened. "
            f"10-year Treasury {t * 100:.2f}% ({when}).")


def buffett_page(results, treasury, as_of=None):
    as_of = as_of or dt.datetime.now(dt.timezone.utc)
    by_score = lambda rows: sorted(rows, key=lambda r: (-r["bm_score"], -(r["oe_yield"] or 0)))
    picks = by_score([r for r in results if buffett.is_pick(r) and not r["financial"]])
    fin = by_score([r for r in results if buffett.is_pick(r) and r["financial"]])
    # Great businesses whose price is too high today: the waiting list.
    wonderful = by_score([r for r in results if not buffett.is_pick(r) and not r["financial"] and not r["reit"]
                          and r["roe_avg"] is not None and r["roe_avg"] >= 0.20 and r["roe_min"] >= 0.15
                          and r["all_profitable"] and (r["fcf_conversion"] or 0) >= 0.8
                          and r["capex_ratio"] is not None and r["capex_ratio"] <= 0.35
                          and r["debt_years"] is not None and r["debt_years"] <= 3])
    parts = [
        "# Buffett-Munger-style stock screen",
        "",
        _updated(results, treasury, as_of) + f" {len(picks) + len(fin)} pass the core screen. "
        "Back to the [overview](README.md) · [Lynch screen](LYNCH.md). "
        "**A starting list for research, not advice.** The checks below find the numbers a great business leaves "
        "behind; whether its moat lasts and its managers are able and honest is the part you have to judge. "
        "Watch the Lynch type column: five good years for a shipping line or homebuilder (\"cyclical\") can be a "
        "boom, not a moat.",
        "",
        "Jump to: [Picks](#picks) · [Financials](#financials) · [Wonderful, not cheap](#wonderful-not-cheap) · "
        "[How it works](#how-it-works)",
        "",
        _section("Picks", "Return on equity averaging 15%+ over five years and never below 10%, profitable all six "
                 "years and earning more than five years ago, cash earnings at least 70% of reported profit, capital "
                 "spending under half of operating cash, debt payable from four years' profit, P/E 30 or less and an "
                 "owner earnings yield at least 60% of the 10-year Treasury yield.", picks, BM_COLS, 50),
        _section("Financials", "Banks and insurers (Berkshire's own core) that pass on returns, consistency and "
                 "price; cash flow and debt tests don't apply, so the price test uses the earnings yield.",
                 fin, BM_COLS, 25),
        _section("Wonderful, not cheap", "The best businesses by these numbers (ROE averaging 20%+ and never below "
                 "15%, cash earnings 80%+ of profit, capital-light, debt under three years' profit) that fail the "
                 "screen, mostly on price. Munger's watch list: wait for the price to come to you.",
                 wonderful, BM_COLS, 30),
        BM_HOW,
    ]
    return "\n".join(parts) + "\n"


def overview(results, treasury, as_of=None):
    as_of = as_of or dt.datetime.now(dt.timezone.utc)
    lynch_n = sum(screen.is_pick(r) for r in results)
    lynch_f = sum(screen.is_pick(r, financials=True) for r in results)
    bm_n = sum(buffett.is_pick(r) and not r["financial"] for r in results)
    bm_f = sum(buffett.is_pick(r) and r["financial"] for r in results)
    both = sorted([r for r in results if lynch_pick(r) and buffett.is_pick(r)], key=both_rank)
    near = sorted([r for r in results if r not in both and min(r["score"], r["bm_score"]) >= 50
                   and "check data" not in r["flags"]], key=both_rank)
    parts = [
        "# Lynch and Buffett-Munger stock screens",
        "",
        _updated(results, treasury, as_of),
        "",
        f"- [**Peter Lynch screen**](LYNCH.md): growth at a reasonable price. {lynch_n} picks, plus {lynch_f} financials.",
        f"- [**Buffett-Munger screen**](BUFFETT.md): wonderful businesses at fair prices. {bm_n} picks, plus {bm_f} financials.",
        "",
        "The two investors look for different things. Lynch wants earnings growing faster than the P/E (PEG under 1), "
        "with little debt. Buffett and Munger want high, steady returns on capital, cash that doesn't have to go back "
        "into the business, and a price that pays a decent yield on those owner earnings. A company that passes both is "
        "a high-quality business, still growing, that the market isn't charging much for. That is rare, and "
        "worth asking why: sometimes the market knows something the numbers don't show yet.",
        "",
        "**A starting list for research, not advice.**",
        "",
        _section("Pass both", "Picks on both screens, ranked by the weaker of the two scores.", both, BOTH_COLS),
        _section("Close on both", "Score 50 or more on both screens without passing both. Usually one test fails "
                 "(often debt, a cyclical label, or price); the flags and the two pages say which.",
                 near, BOTH_COLS, 30),
        "Code and how to run it: [USAGE.md](USAGE.md). The full table of every company and metric is the `screen-csv` "
        "artifact on each workflow run.",
    ]
    return "\n".join(parts) + "\n"


BM_HOW = """## How it works

Same data as the [Lynch screen](LYNCH.md): SEC XBRL frames, Nasdaq prices, and the 10-year Treasury yield from
the US Treasury's daily yield curve. All figures are company-wide dollars.

| Column | Meaning |
|---|---|
| ROE 5y | Average return on equity over the last five fiscal years (profit ÷ equity at each year end). ᶜ = equity is negative from buybacks, so this is return on equity plus long-term debt instead |
| ROE low | The worst of those five years |
| Growth 5y | Net income growth per year over five years |
| Cash/profit | Owner earnings ÷ net income over the last three years. Owner earnings = operating cash flow − capital spending. Under ~70% means profits aren't turning into cash |
| Capex/cash | Capital spending ÷ operating cash flow over three years. Low = the business doesn't need its earnings to stand still |
| Debt yrs | Long-term debt ÷ last year's profit: years to pay it off. "0?" = no debt figure reported |
| Gross mgn | Gross profit ÷ revenue, last fiscal year (blank where companies don't report gross profit) |
| Owner yield | Owner earnings (three-year average) ÷ market value: the return a buyer of the whole company would get. Compared with the 10-year Treasury. Blank for financials |
| Score | 0–100: ROE level 20, ROE floor 10, profitable every year 8, 5-year growth 7, cash conversion 10, light capex 10, low debt 10, high stable gross margin 5, buybacks 5, owner yield vs Treasury 15; minus 10 for P/E over 35, minus 5 for three or more down years. Financials get fixed points for the cash flow, capex and debt tests |

Known gaps: capital spending includes growth spending, so fast-expanding companies look worse than Buffett's
maintenance-only owner earnings would show; acquisitions aren't counted as capital spending; ROE flatters companies
with a lot of debt (the debt test catches the worst); nothing here measures the moat or management.
"""
