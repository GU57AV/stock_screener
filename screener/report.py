"""The Markdown page (README.md in the repo) and a CSV of every company screened."""
import csv
import datetime as dt

from . import buffett, insiders
from .screen import MIN_MCAP, fmt_pct, is_pick

CSV_FIELDS = ["ticker", "name", "category", "score", "pick", "mcap", "price", "pe", "peg", "div_adj", "growth",
              "g3", "g5", "yield", "buyback_yield", "de", "net_cash_pct", "book_to_price", "sales_growth",
              "inventory_growth", "earnings", "ttm_end", "fiscal_year", "sector", "industry", "flags",
              "bm_score", "bm_pick", "roe_avg", "roe_min", "roc", "fcf_conversion", "capex_ratio", "debt_years",
              "gross_margin", "margin_range", "owner_earnings", "oe_yield", "down_years",
              "mf_rank", "mf_ey", "mf_roc", "f_score", "f_tests", "ncav", "price_to_ncav", "z",
              "ins_buyers", "ins_buy", "ins_sell", "p_tbv", "tce_ratio", "roa", "npa_ratio", "texas", "cre_conc", "price_to_ntb", "current_ratio",
              "fdic_alerts", "cik"]


def _money(x):
    if x is None:
        return ""
    for div, unit in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if abs(x) >= div:
            return f"{x / div:.1f}{unit}"
    return f"{x:,.0f}"


def _num(x, d=1):
    return "" if x is None else f"{x:.{d}f}"


def _link(r):
    return f"[{r['ticker']}](https://finance.yahoo.com/quote/{r['ticker'].replace('/', '-')})"


def _name(r, width=28):
    n = r["name"].replace("|", "/")
    return n if len(n) <= width else n[: width - 1] + "…"


COLUMNS = [
    ("Ticker", _link),
    ("Company", _name),
    ("Score", lambda r: str(r["score"])),
    ("Mkt cap", lambda r: _money(r["mcap"])),
    ("P/E", lambda r: _num(r["pe"])),
    ("Growth", lambda r: fmt_pct(r["growth"])),
    ("PEG", lambda r: _num(r["peg"], 2)),
    ("Yield", lambda r: fmt_pct(r["yield"], 1)),
    ("(G+Y)/PE", lambda r: _num(r["div_adj"], 2)),
    ("Debt/Eq", lambda r: "" if r["financial"] else (_num(r["de"], 2) if r["debt_known"] else "0?")),
    ("Net cash", lambda r: fmt_pct(r["net_cash_pct"])),
    ("Z", lambda r: _num(r.get("z"))),
    ("Insiders", lambda r: insiders.label(r)),
    ("Flags", lambda r: ", ".join(r["flags"])),
]


def table(rows, extra=None):
    cols = COLUMNS + (extra or [])
    lines = ["| " + " | ".join(c[0] for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(c[1](r) for c in cols) + " |")
    return "\n".join(lines)


def section(title, blurb, rows, n, key, extra=None):
    rows = sorted(rows, key=key)[:n]
    if not rows:
        return f"## {title}\n\n{blurb}\n\nNone today.\n"
    return f"## {title}\n\n{blurb}\n\n{table(rows, extra)}\n"


def page(results, as_of=None):
    as_of = as_of or dt.datetime.now(dt.timezone.utc)
    picks = [r for r in results if is_pick(r)]
    by_score = lambda r: (-r["score"], r["peg"] if r["peg"] is not None else 99)
    # Financials and REITs have their own yardsticks; keep them out of the category lists.
    cat = lambda name: [r for r in results if r["category"] == name and r["pe"] and not r["financial"]
                        and not r["reit"]]
    parts = [
        "# Peter Lynch-style stock screen",
        "",
        f"Updated {as_of:%Y-%m-%d %H:%M} UTC from SEC EDGAR filings and Yahoo Finance prices. "
        f"{len(results):,} US-listed companies over ${MIN_MCAP / 1e6:.0f}M screened, {len(picks)} pass the core screen. "
        "Back to the [overview](README.md). "
        "**A starting list for research, not advice:** Lynch's point was to know the story behind every stock you own.",
        "",
        "Jump to: [Picks](#picks) · [Financials](#financials) · [Fast growers](#fast-growers) · "
        "[Stalwarts](#stalwarts) · [Slow growers](#slow-growers) · [Asset plays](#asset-plays) · [Turnarounds](#turnarounds) · "
        "[Insider buying](#insider-buying) · [Cyclicals](#cyclicals) · [How it works](#how-it-works)",
        "",
        section("Picks",
                "PEG ≤ 1, earnings growth 10–50% a year, profitable in each of the last 4–6 years, debt under half of "
                "equity, inventories not outrunning sales, earnings not falling, not a cyclical, REIT or financial.",
                picks, 50, by_score),
        section("Financials",
                "Banks, insurers, brokers and lenders that pass the same test apart from debt, which works "
                "differently for them. Lynch liked well-run savings banks trading below book value; check the "
                "loan book and book value (Book/price, 1.0 = trading at book).",
                [r for r in results if is_pick(r, financials=True)], 25, by_score,
                [("Book/price", lambda r: _num(r["book_to_price"], 2))]),
        section("Fast growers", "Earnings growing 20% a year or more. Lynch's favourite, as long as the price "
                "hasn't run ahead of the growth (PEG under 1).",
                [r for r in cat("fast grower") if r["peg"] and r["peg"] <= 1.5], 25, by_score),
        section("Stalwarts", "Big companies (over $10B) growing 10–20%. Buy at a sensible PEG, sell after a 30–50% "
                "gain, repeat.", [r for r in cat("stalwart") if r["peg"] and r["peg"] <= 1.5], 20, by_score),
        section("Slow growers", "Growing under 10%: owned for the dividend, so ranked by (growth + yield) / P/E. "
                "Yield 3% or more.", [r for r in cat("slow grower") if r["yield"] >= 0.03], 15,
                lambda r: -(r["div_adj"] or 0)),
        section("Asset plays", "Net cash worth 30% or more of the market value, and profitable. "
                "Lynch: subtract the cash, and see what you're paying for the business.",
                cat("asset play"), 15, lambda r: -(r["net_cash_pct"] or 0),
                [("Ex-cash P/E", lambda r: _num((r["mcap"] - r["net_cash"]) / r["earnings"]) if r["net_cash"] is not None else "")]),
        section("Turnarounds", "Lost money in one of the last two fiscal years, profitable over the last twelve months. "
                "Check the balance sheet: survival comes first.", cat("turnaround"), 15,
                lambda r: (r["de"] if r["de"] is not None else 9, r["pe"])),
        section("Insider buying", "Profitable companies where two or more officers or directors bought shares "
                "on the open market in the last four published quarters of Form 4 filings. Lynch: insiders sell "
                "for many reasons but buy for one. Ranked by how many insiders bought, then by purchases as a share "
                "of market value; not a pick list "
                "on its own, but worth knowing about anything on the lists above.",
                [r for r in results if r.get("ins_buyers", 0) >= 2 and r["pe"] and not r["reit"]], 25,
                lambda r: (-r["ins_buyers"], -(r["ins_buy"] / r["mcap"])),
                [("Bought", lambda r: f"${insiders._m(r['ins_buy'])}"),
                 ("Bought / mkt cap", lambda r: fmt_pct(r["ins_buy"] / r["mcap"], 2))]),
        section("Cyclicals", "Autos, steel, chemicals, energy, airlines, homebuilders, chips and similar. A low P/E here "
                "often means earnings are at their peak; Lynch bought cyclicals when P/Es were high and earnings "
                "depressed. Shown by PEG for reference, never picked.",
                [r for r in cat("cyclical") if r["peg"]], 15, lambda r: r["peg"]),
        HOW,
    ]
    return "\n".join(parts) + "\n"


HOW = """## How it works

Each run pulls about 150 SEC XBRL "frames" (one reported figure for every US-GAAP filer per period). Market values are
Yahoo Finance prices times the share counts in each company's latest report, all share classes included. Figures are company-wide dollars, never per share, so splits can't distort them.

| Column | Meaning |
|---|---|
| P/E | Market value ÷ net income over the last twelve months (last fiscal year if the quarters don't line up) |
| Growth | Net income growth per year: the lower of the 3- and 5-year rates, to fiscal year end, capped at three-year sales growth + 10 points (flag **growth > sales** when the cap bites by 5+ points). Profit can't outrun sales for long |
| PEG | P/E ÷ growth (in %), with growth capped at 50%. Lynch: 1 is fair, 0.5 a bargain, 2 expensive |
| (G+Y)/PE | Growth % plus dividend yield %, ÷ P/E. Under 1 poor, 1.5 okay, 2+ very good |
| Yield | Common dividends paid last fiscal year ÷ market value |
| Debt/Eq | Long-term debt ÷ shareholders' equity at the latest quarter. "0?" = no debt figure reported. Blank for financials |
| Z | Altman Z-score, bankruptcy risk: under 1.81 distress, 1.81–2.99 grey zone, over 2.99 safe. Blank for financials |
| Insiders | Officers and directors who bought shares on the open market in the last four published quarters of Form 4 filings, and how much they spent ("3 bought $1.2M"). If none bought, total open-market sales ("sold $5M"), leaving out sales under pre-arranged 10b5-1 plans. Grants, option exercises and large outside holders are ignored |
| Net cash | (Cash + short-term investments − long-term debt) ÷ market value. Blank for financials |
| Score | 0–100: (G+Y)/PE 30, growth in the 15–30% sweet spot 15, low debt 15 (financials get the 15), net cash 10, profitable every year 10, buybacks 5, inventories in line 5; minus points for the red flags |

Cyclicals are companies in a boom-and-bust industry whose earnings behave like it: a loss, a 30%+ fall in a year, or
growth of 20%+ a year (an upswing). Steady companies in those industries aren't labelled cyclical.

Flags: **growth >50%** (Lynch was wary of hot growth), **inventory > sales** (inventories up 10 points more than sales,
year on year), **earnings falling** (last twelve months 15%+ below the last fiscal year), **slowing** (3-year growth
5+ points below 5-year), **high debt**, **negative equity**, **distress (Z)** (Altman Z-score under 1.81, see the
[overview](README.md#altman-z-score)), **check data** (P/E under 2.5: almost always results in another currency
tagged as dollars; never picked).

Code and how to run it: [USAGE.md](USAGE.md). Known gaps: net income growth flatters companies that issue lots of shares; one-off gains and write-downs aren't
removed; banks and insurers don't fit the debt test; Lynch's insider-buying and institutional-ownership checks aren't
here. The full table is the `screen.csv` artifact on each workflow run.
"""


def write_csv(results, path):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in sorted(results, key=lambda r: -r["score"]):
            row = dict(r)
            row["flags"] = "; ".join(r["flags"])
            row["fdic_alerts"] = "; ".join(r.get("fdic_alerts") or [])
            row["pick"] = is_pick(r) or is_pick(r, financials=True)
            row["bm_pick"] = buffett.is_pick(r)
            for k in ("pe", "peg", "div_adj", "growth", "g3", "g5", "yield", "buyback_yield", "de", "net_cash_pct",
                      "book_to_price", "sales_growth", "inventory_growth", "roe_avg", "roe_min", "roc",
                      "fcf_conversion", "capex_ratio", "debt_years", "gross_margin", "margin_range", "oe_yield",
                      "mf_ey", "mf_roc", "price_to_ncav", "z"):
                if isinstance(row.get(k), float):
                    row[k] = round(row[k], 4)
            w.writerow(row)
