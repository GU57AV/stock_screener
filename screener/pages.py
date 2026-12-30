"""The Buffett-Munger page (BUFFETT.md) and the overview with companies that do well on both screens (README.md)."""
import datetime as dt

from . import data, banks, buffett, graham, insiders, quant, screen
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
    ("Z", lambda r: _num(r["z"])),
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
    ("Z", lambda r: _num(r["z"])),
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
    return (f"Updated {as_of:%Y-%m-%d %H:%M} UTC from SEC EDGAR filings and {data.PRICE_SOURCE}. "
            f"{len(results):,} US-listed companies over ${MIN_MCAP / 1e6:.0f}M screened. "
            f"10-year Treasury {t * 100:.2f}% ({when}).")


def buffett_page(results, treasury, as_of=None):
    as_of = as_of or dt.datetime.now(dt.timezone.utc)
    by_score = lambda rows: sorted(rows, key=lambda r: (-r["bm_score"], -(r["oe_yield"] or 0)))
    picks = by_score([r for r in results if buffett.is_pick(r) and not r["financial"]])
    fin = by_score([r for r in results if buffett.is_pick(r) and r["financial"]])
    cyc = by_score([r for r in results if buffett.is_pick(r, allow_cyclical=True) and not buffett.is_pick(r)
                    and not r["financial"]])
    # Great businesses whose price is too high today: the waiting list.
    wonderful = by_score([r for r in results if not buffett.is_pick(r) and not r["financial"] and not r["reit"]
                          and not r["cyclical"] and (r["roc"] or 0) >= 0.12
                          and r["roe_avg"] is not None and r["roe_avg"] >= 0.20 and r["roe_min"] >= 0.15
                          and r["all_profitable"] and (r["fcf_conversion"] or 0) >= 0.8
                          and r["capex_ratio"] is not None and r["capex_ratio"] <= 0.35
                          and r["debt_years"] is not None and r["debt_years"] <= 3])
    parts = [
        "# Buffett-Munger-style stock screen",
        "",
        _updated(results, treasury, as_of) + f" {len(picks) + len(fin)} pass the core screen. "
        "Back to the [overview](README.md). "
        "**A starting list for research, not advice.** The checks below find the numbers a great business leaves "
        "behind; whether its moat lasts and its managers are able and honest is the part you have to judge. "
        "Watch the Lynch type column: five good years for a shipping line or homebuilder (\"cyclical\") can be a "
        "boom, not a moat.",
        "",
        "Jump to: [Picks](#picks) · [Financials](#financials) · [Cyclicals that pass](#cyclicals-that-pass) · "
        "[Wonderful, not cheap](#wonderful-not-cheap) · "
        "[How it works](#how-it-works)",
        "",
        _section("Picks", "Return on equity averaging 15%+ over five years and never below 10%, profitable all six "
                 "years and earning more than five years ago, cash earnings at least 70% of reported profit, capital "
                 "spending under half of operating cash, debt payable from four years' profit, return on equity plus debt 12%+, "
                 "not a cyclical, P/E 30 or less and an "
                 "owner earnings yield at least 60% of the 10-year Treasury yield.", picks, BM_COLS, 50),
        _section("Financials", "Banks and insurers (Berkshire's own core) that pass on returns, consistency and "
                 "price; cash flow and debt tests don't apply, so the price test uses the earnings yield.",
                 fin, BM_COLS, 25),
        _section("Cyclicals that pass", "Pass every test but earn their living in a boom-and-bust industry "
                 "(shipping, homebuilding, metals, fertilizer, autos) with earnings that have swung. Buffett called "
                 "commodity businesses terrible ones: five good years can be the top of the cycle. Listed, not picked.",
                 cyc, BM_COLS, 30),
        _section("Wonderful, not cheap", "The best businesses by these numbers (ROE averaging 20%+ and never below "
                 "15%, cash earnings 80%+ of profit, capital-light, debt under three years' profit) that fail the "
                 "screen, mostly on price. Munger's watch list: wait for the price to come to you.",
                 wonderful, BM_COLS, 30),
        BM_HOW,
    ]
    return "\n".join(parts) + "\n"


def screens(cutoff):
    """(short, name, page, test) for every screen, in the order the overview lists them."""
    return [
        ("Lynch", "Peter Lynch", "LYNCH.md", lynch_pick),
        ("Buffett", "Buffett-Munger", "BUFFETT.md", buffett.is_pick),
        ("Magic", "Greenblatt Magic Formula", "MAGIC.md", quant.magic_pick),
        ("Piotroski", "Piotroski F-score", "PIOTROSKI.md", lambda r: quant.piotroski_pick(r, cutoff)),
        ("Graham", "Graham's enterprising investor", "GRAHAM.md", graham.pick),
        ("Bank", "Banks below tangible book", "BANKS.md", banks.pick),
    ]


MULTI_COLS = [
    ("Ticker", _link),
    ("Company", _name),
    ("Passes", lambda r: ", ".join(r["passes"])),
    ("Mkt cap", lambda r: _money(r["mcap"])),
    ("P/E", lambda r: _num(r["pe"])),
    ("PEG", lambda r: _num(r["peg"], 2)),
    ("ROE 5y", _returns),
    ("Owner yield", lambda r: "" if r["financial"] else fmt_pct(r["oe_yield"], 1)),
    ("F", lambda r: "" if r["f_score"] is None else f"{r['f_score']}/{r['f_tests']}"),
    ("Z", lambda r: _num(r["z"])),
    ("P/TBV", lambda r: "" if r.get("p_tbv") is None else _num(r["p_tbv"], 2) + ("*" if r.get("pref_unknown") else "")),
    ("Insiders", lambda r: insiders.label(r)),
    ("Sector", lambda r: r["sector"] or ""),
    ("Flags", lambda r: ", ".join(r["flags"])),
]


def overview(allres, results, treasury, cutoff, stress=None, as_of=None):
    as_of = as_of or dt.datetime.now(dt.timezone.utc)
    scr = screens(cutoff)
    for r in allres:
        r["passes"] = [short for short, _, _, test in scr if test(r)]
    multi = sorted([r for r in allres if len(r["passes"]) >= 2],
                   key=lambda r: (-len(r["passes"]), -min(r["score"], r["bm_score"]), -r["bm_score"]))
    both = sorted([r for r in results if lynch_pick(r) and buffett.is_pick(r)], key=both_rank)
    near = sorted([r for r in results if r not in both and min(r["score"], r["bm_score"]) >= 50
                   and "check data" not in r["flags"]], key=both_rank)
    lines = [f"- [**{name}**]({page}): {sum(test(r) for r in allres)} picks. {BLURB[short]}"
             for short, name, page, test in scr]
    parts = [
        "# Stock screens",
        "",
        _updated(results, treasury, as_of),
        "",
        *lines,
        "",
        "**A starting list for research, not advice.** Every screen here reads the numbers a company reports; none "
        "can tell you whether its products will still sell in five years. Passing several screens means the numbers "
        "agree from several angles, which is worth a closer look, and worth asking why the market disagrees.",
        "",
        "How have the screens done? See the [self-check](SELFCHECK.md): a backtest and a live record, updated weekly.",
        "",
        "Jump to: [Most screens](#most-screens) · [Top 10 of each screen](#top-10-of-each-screen) · "
        "[Lynch and Buffett-Munger](#pass-both) · [Bank stress alerts](#bank-stress-alerts) · "
        "[Altman Z-score](#altman-z-score)",
        "",
        _section("Most screens", "Companies on two or more of the six pick lists, most first. P/TBV (price to "
                 "tangible book) is shown for banks.", multi, MULTI_COLS),
        top10(allres, results, cutoff),
        _section("Pass both", "On both the Lynch and the Buffett-Munger pick lists: a high-quality business, still "
                 "growing, that the market isn't charging much for. Ranked by the weaker of the two scores.",
                 both, BOTH_COLS),
        _section("Close on both", "Score 50 or more on both of those screens without passing both. Usually one test "
                 "fails (often debt, a cyclical label, or price); the flags and the two pages say which.",
                 near, BOTH_COLS, 30),
        stress_section(stress),
        Z_HOW,
        "Code and how to run it: [USAGE.md](USAGE.md). The full table of every company and metric is the `screen-csv` "
        "artifact on each workflow run.",
    ]
    return "\n".join(parts) + "\n"


def top10(allres, results, cutoff):
    """The first ten of each pick list, in each page's own order, with the figure that list is ranked on."""
    scr = {short: (name, page, test) for short, name, page, test in screens(cutoff)}
    nonfin = lambda rows: [r for r in rows if not r["financial"]]
    lists = [
        ("Lynch", sorted(nonfin(r for r in results if scr["Lynch"][2](r)), key=lambda r: (-r["score"], r["peg"] or 99)),
         "PEG", lambda r: _num(r["peg"], 2)),
        ("Buffett", sorted(nonfin(r for r in results if scr["Buffett"][2](r)),
                           key=lambda r: (-r["bm_score"], -(r["oe_yield"] or 0))),
         "ROE 5y", _returns),
        ("Magic", sorted((r for r in results if scr["Magic"][2](r)), key=lambda r: r["mf_rank"]),
         "Return on capital", lambda r: fmt_pct(r["mf_roc"])),
        ("Piotroski", sorted((r for r in results if scr["Piotroski"][2](r)),
                             key=lambda r: (-r["f_score"], -(r["book_to_price"] or 0))),
         "F", lambda r: f"{r['f_score']}/{r['f_tests']}"),
        ("Graham", sorted((r for r in results if scr["Graham"][2](r)), key=lambda r: r["price_to_ntb"]),
         "Price / net tangible assets", lambda r: _num(r["price_to_ntb"], 2)),
        ("Bank", sorted((r for r in allres if scr["Bank"][2](r)), key=lambda r: r["p_tbv"]),
         "P/TBV", lambda r: _num(r["p_tbv"], 2)),
    ]
    out = ["## Top 10 of each screen", "",
           "The first ten on each pick list (financials left out of Lynch and Buffett-Munger; they have their own "
           "lists on those pages). The full lists, with every column and the method, are on each screen's page.", ""]
    for short, rows, label, fn in lists:
        name, page, _ = scr[short]
        cols = [("Ticker", _link), ("Company", _name), ("Mkt cap", lambda r: _money(r["mcap"])),
                ("P/E", lambda r: _num(r["pe"])), (label, fn), ("Z", lambda r: _num(r["z"])),
                ("Flags", lambda r: ", ".join(r["flags"]))]
        out += [f"### [{name}]({page})", "", _table(rows[:10], cols) if rows else "None today.",
                "", f"[All {len(rows)} →]({page})", ""]
    return "\n".join(out)


def stress_section(stress):
    from .bank_page import stress_table
    if not stress or not stress.get("date"):
        return "## Bank stress alerts\n\nFDIC call-report data unavailable this run.\n"
    banks = stress["banks"]
    closed = stress.get("closed") or []
    failed = [b["name"] for b in closed if b["failed"]]
    note = ""
    if closed:
        note = (f"Not counted: {len(closed)} flagged banks that have closed since"
                + (f", of which the FDIC took over {', '.join(failed)}" if failed else "")
                + ". See [what happened to them](BANKS.md#closed-since-that-report).\n\n")
    return (f"## Bank stress alerts\n\nFDIC-insured banks of every size, listed or private, whose call report for "
            f"{stress['date']} shows sudden stress: bad loans, the Texas ratio or write-offs jumping, heavy losses, "
            f"capital falling while losing money, or deposits running off. {len(banks)} today; the ten with the most "
            f"warning signs below, all of them on the [bank page](BANKS.md#stress-alerts-all-fdic-insured-banks). "
            f"A new alert opens a GitHub issue on this repository.\n\n" + note + stress_table(banks[:10]) + "\n")


BLURB = {
    "Lynch": "Growth at a reasonable price: PEG under 1, little debt.",
    "Buffett": "Wonderful businesses at fair prices: high steady returns on equity, real cash, little debt.",
    "Magic": f"Greenblatt's top {quant.MAGIC_TOP}: high return on capital and a high earnings yield, ranked together.",
    "Piotroski": "Cheapest fifth by book value with an F-score of 8 or 9: cheap and getting stronger.",
    "Graham": "Sound companies near the value of their tangible assets: strong balance sheet, steady earnings, a dividend.",
    "Bank": "Lynch's savings-bank checklist: at or below tangible book, well capitalised, about 1% return on assets.",
}

Z_HOW = """## Altman Z-score

The **Z** column on every page is Edward Altman's 1968 bankruptcy-risk score:
1.2 × working capital / assets + 1.4 × retained earnings / assets + 3.3 × operating profit / assets
+ 0.6 × market value / liabilities + 1.0 × sales / assets.
Under 1.81 is the distress zone (flagged **distress (Z)**), 1.81–2.99 grey, over 2.99 safe. It was fitted to
manufacturers, so read it loosely for service and software companies (whose low assets push it up) and companies
that have bought back a lot of stock (whose low retained earnings push it down). Blank for financials.
"""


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
