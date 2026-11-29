"""BANKS.md: banks at or below tangible book value."""
import datetime as dt

from . import banks, insiders
from .pages import _section
from .quant_pages import _head
from .report import _link, _money, _name, _num, fmt_pct


def _ptbv(r):
    return _num(r["p_tbv"], 2) + ("*" if r.get("pref_unknown") else "")


def banks_page(allres, treasury, as_of=None):
    as_of = as_of or dt.datetime.now(dt.timezone.utc)
    pool = [r for r in allres if r.get("bank") and r["p_tbv"] is not None and r["mcap"] >= banks.BANK_MIN_MCAP]
    picks = sorted([r for r in pool if banks.pick(r)], key=lambda r: r["p_tbv"])
    near = sorted([r for r in pool if 1.0 < r["p_tbv"] <= 1.25 and banks.problem(r) is None],
                  key=lambda r: r["p_tbv"])
    left_out = sorted([r for r in pool if r["p_tbv"] <= 1.0 and banks.problem(r)], key=lambda r: r["p_tbv"])
    cols = [
        ("Ticker", _link),
        ("Company", _name),
        ("Mkt cap", lambda r: _money(r["mcap"])),
        ("P/TBV", _ptbv),
        ("Tangible equity / assets", lambda r: fmt_pct(r["tce_ratio"], 1)),
        ("ROA", lambda r: fmt_pct(r["roa"], 2)),
        ("ROTCE", lambda r: fmt_pct(r["rotce"], 1)),
        ("P/E", lambda r: _num(r["pe"])),
        ("Yield", lambda r: fmt_pct(r["yield"], 1)),
        ("Insiders", insiders.label),
        ("Flags", lambda r: ", ".join(r["flags"])),
    ]
    out_cols = cols[:8] + [("Left out because", banks.problem)]
    n_banks = sum(1 for r in allres if r.get("bank") and r["mcap"] >= banks.BANK_MIN_MCAP)
    median = sorted(r["p_tbv"] for r in pool)[len(pool) // 2] if pool else None
    parts = _head("Banks below tangible book", allres, treasury, as_of, len(picks),
                  "Lynch's favourite hunting ground in the early 1990s: well-run savings and small commercial banks "
                  "selling below what their loans and securities are worth on the books. Read the latest 10-Q for "
                  "bad loans and commercial real estate exposure, which this can't check.")
    if median:
        parts += [f"{n_banks} listed banks over ${banks.BANK_MIN_MCAP / 1e6:.0f}M; the median trades at "
                  f"{median:.2f}× tangible book.", ""]
    parts += [
        _section("Picks", "Price at or below tangible book, tangible equity at least 7% of tangible assets, return on "
                 "assets 0.8%+ over the last twelve months, no loss in the last 4–6 years, P/E 15 or less.",
                 picks, cols),
        _section("Close", "Pass the same checks at 1.0–1.25× tangible book.", near, cols, 25),
        _section("Below tangible book, left out", "Cheap against tangible book but failing one of the checks. Thin "
                 "capital or low returns are usually why the market prices them there.", left_out, out_cols, 30),
        BANKS_HOW,
    ]
    return "\n".join(parts) + "\n"


BANKS_HOW = """## How it works

Banks are companies Nasdaq lists under Major Banks, Savings Institutions, Banks or Commercial Banks.

| Column | Meaning |
|---|---|
| P/TBV | Market value ÷ tangible book value. Tangible book = shareholders' equity − goodwill − other intangibles − preferred stock, at the latest quarter. * = the bank pays preferred dividends but doesn't report its preferred balance as a figure SEC data can read, so tangible book is overstated and the ratio understated; check the balance sheet. These are never picked |
| Tangible equity / assets | Tangible book ÷ (total assets − goodwill − intangibles). Lynch wanted equity at least 5.5% of assets and liked 7%+; this uses the stricter tangible version at 7% |
| ROA | Net income over the last twelve months ÷ total assets. Around 1% is a good bank |
| ROTCE | Net income ÷ tangible book: return on tangible common equity |
| Yield | Common dividends paid last fiscal year ÷ market value |

Not checked, and the most important for a bank: non-performing loans, loan losses, commercial real estate and
construction exposure, and unrealised losses on securities held to maturity. All are in the 10-Q.
"""
