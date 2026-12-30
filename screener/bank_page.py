"""BANKS.md: banks at or below tangible book value, and stress alerts for every FDIC-insured bank."""
import datetime as dt
import json
import os

from . import banks, insiders
from .pages import _section, _table
from .quant_pages import _head
from .report import _link, _money, _name, _num, fmt_pct

ALERT_RECORD = os.path.join("history", "bank_alerts.json")


def _ptbv(r):
    return _num(r["p_tbv"], 2) + ("*" if r.get("pref_unknown") else "")


def stress_table(rows):
    """Table of FDIC stress alerts (each row from fdic.analyze)."""
    cols = [
        ("Bank", lambda b: b["name"].replace("|", "/")[:40]),
        ("Where", lambda b: f"{b['city']}, {b['state']}".strip(", ")),
        ("Owned by", lambda b: (b["holder"] or "").replace("|", "/")[:32]),
        ("Assets", lambda b: _money(b["assets"])),
        ("NPA / assets", lambda b: fmt_pct(b["npa_ratio"], 1)),
        ("Texas ratio", lambda b: fmt_pct(b["texas"])),
        ("CRE / capital", lambda b: fmt_pct(b["cre_conc"])),
        ("What changed", lambda b: "; ".join(b["alerts"])),
    ]
    return _table(rows, cols) if rows else "None this quarter."


def closed_table(rows):
    """Banks that showed stress in the latest call report but have closed since."""
    cols = [
        ("Bank", lambda b: b["name"].replace("|", "/")[:40]),
        ("Where", lambda b: f"{b['city']}, {b['state']}".strip(", ")),
        ("Assets", lambda b: _money(b["assets"])),
        ("Closed", lambda b: b["closed"]),
        ("What happened", lambda b: b["what"].replace("|", "/")),
        ("Warning signs in its last call report", lambda b: "; ".join(b["alerts"])),
    ]
    return _table(rows, cols)


def banks_page(allres, treasury, stress=None, as_of=None):
    as_of = as_of or dt.datetime.now(dt.timezone.utc)
    pool = [r for r in allres if r.get("bank") and r["p_tbv"] is not None and r["mcap"] >= banks.BANK_MIN_MCAP]
    picks = sorted([r for r in pool if banks.pick(r)], key=lambda r: r["p_tbv"])
    near = sorted([r for r in pool if 1.0 < r["p_tbv"] <= 1.25 and banks.problem(r) is None],
                  key=lambda r: r["p_tbv"])
    left_out = sorted([r for r in pool if r["p_tbv"] <= 1.0 and banks.problem(r)], key=lambda r: r["p_tbv"])
    listed_alerts = sorted([r for r in allres if r.get("bank") and r.get("fdic_alerts")],
                           key=lambda r: (-len(r["fdic_alerts"]), -r["mcap"]))
    cols = [
        ("Ticker", _link),
        ("Company", _name),
        ("Mkt cap", lambda r: _money(r["mcap"])),
        ("P/TBV", _ptbv),
        ("Tangible equity / assets", lambda r: fmt_pct(r["tce_ratio"], 1)),
        ("ROA", lambda r: fmt_pct(r["roa"], 2)),
        ("ROTCE", lambda r: fmt_pct(r["rotce"], 1)),
        ("NPA / assets", lambda r: fmt_pct(r["npa_ratio"], 2)),
        ("Texas ratio", lambda r: fmt_pct(r["texas"])),
        ("CRE / capital", lambda r: fmt_pct(r.get("cre_conc"))),
        ("P/E", lambda r: _num(r["pe"])),
        ("Yield", lambda r: fmt_pct(r["yield"], 1)),
        ("Insiders", insiders.label),
        ("Flags", lambda r: ", ".join(r["flags"])),
    ]
    out_cols = cols[:11] + [("Left out because", banks.problem)]
    alert_cols = cols[:4] + [("CRE / capital", lambda r: fmt_pct(r.get("cre_conc"))),
                             ("What changed (FDIC call report)", lambda r: "; ".join(r["fdic_alerts"]))]
    n_banks = sum(1 for r in allres if r.get("bank") and r["mcap"] >= banks.BANK_MIN_MCAP)
    median = sorted(r["p_tbv"] for r in pool)[len(pool) // 2] if pool else None
    parts = _head("Banks below tangible book", allres, treasury, as_of, len(picks),
                  "Lynch's favourite hunting ground in the early 1990s: well-run savings and small commercial banks "
                  "selling below what their loans and securities are worth on the books. Read the latest 10-Q too: "
                  "no screen sees everything in a loan book.")
    if median:
        parts += [f"{n_banks} listed banks over ${banks.BANK_MIN_MCAP / 1e6:.0f}M; the median trades at "
                  f"{median:.2f}× tangible book.", ""]
    parts += [
        "Jump to: [Picks](#picks) · [Close](#close) · [Left out](#below-tangible-book-left-out) · "
        "[Stress alerts: listed banks](#stress-alerts-listed-banks) · "
        "[Stress alerts: all FDIC-insured banks](#stress-alerts-all-fdic-insured-banks) · [How it works](#how-it-works)",
        "",
        _section("Picks", "Price at or below tangible book, tangible equity at least 7% of tangible assets, return on "
                 "assets 0.8%+ over the last twelve months, non-performing assets at most 2% of assets, Texas ratio "
                 "at most 50%, commercial real estate loans at most 300% of capital, no FDIC stress alert, no loss "
                 "in the last 4–6 years, P/E 15 or less.", picks, cols),
        _section("Close", "Pass the same checks at 1.0–1.25× tangible book.", near, cols, 25),
        _section("Below tangible book, left out", "Cheap against tangible book but failing one of the checks. Thin "
                 "capital, low returns, bad loans or a concentrated loan book are usually why the market prices "
                 "them there.", left_out, out_cols, 30),
        _section("Stress alerts: listed banks", "Listed banks whose own banks' latest FDIC call report shows sudden "
                 "stress (see below). Never picked while the alert stands.", listed_alerts, alert_cols),
    ]
    if stress and stress.get("date"):
        parts += [f"## Stress alerts: all FDIC-insured banks\n\nEvery insured bank, listed or private, of any size, whose "
                  f"call report for {stress['date']} shows sudden stress against the quarter before: two or more "
                  "warning signs, or one severe one (bad loans up to 3%+ of assets, a Texas ratio of 100%+, losses of "
                  "2%+ of assets a year). Private banks can't be bought, but this is how to check the bank that holds "
                  "your deposits.\n\n" + stress_table(stress["banks"]) + "\n"]
        if stress.get("closed"):
            parts += ["## Closed since that report\n\nBanks that showed the same warning signs but no longer exist, so "
                      "they aren't counted as alerts. Most closures are ordinary mergers; only those marked **Failed** "
                      "were taken over by the FDIC.\n\n" + closed_table(stress["closed"]) + "\n"]
    parts.append(BANKS_HOW)
    return "\n".join(parts) + "\n"


def record_alerts(stress, out_dir, log=print):
    """Keep the current alerts in history/bank_alerts.json; write new_alerts.md (for a GitHub issue) listing banks
    whose alert is new since the last run."""
    if not stress or not stress.get("date"):
        return
    path = os.path.join(out_dir, ALERT_RECORD)
    old = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            old = json.load(fh).get("banks", {})
    now = {str(b["cert"]): {"name": b["name"], "state": b["state"], "alerts": b["alerts"]} for b in stress["banks"]}
    new = [b for b in stress["banks"] if str(b["cert"]) not in old]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"date": str(stress["date"]), "banks": now}, fh, indent=1, sort_keys=True)
    issue = os.path.join(out_dir, "new_alerts.md")
    if new:
        with open(issue, "w", encoding="utf-8") as fh:
            fh.write(f"{len(new)} FDIC-insured bank(s) newly showing sudden stress in their call report for "
                     f"{stress['date']}. Full list: [BANKS.md](../blob/main/BANKS.md#stress-alerts-all-fdic-insured-banks)."
                     "\n\n" + stress_table(new) + "\n\nNot advice; call-report figures can be revised.\n")
        log(f"{len(new)} new bank stress alert(s): wrote {issue}")
    elif os.path.exists(issue):
        os.remove(issue)


BANKS_HOW = """## How it works

Banks are companies Nasdaq lists under Major Banks, Savings Institutions, Banks or Commercial Banks.

| Column | Meaning |
|---|---|
| P/TBV | Market value ÷ tangible book value. Tangible book = shareholders' equity − goodwill − other intangibles − preferred stock, at the latest quarter. * = the bank pays preferred dividends but doesn't report its preferred balance as a figure SEC data can read, so tangible book is overstated and the ratio understated; check the balance sheet. These are never picked |
| Tangible equity / assets | Tangible book ÷ (total assets − goodwill − intangibles). Lynch wanted equity at least 5.5% of assets and liked 7%+; this uses the stricter tangible version at 7% |
| ROA | Net income over the last twelve months ÷ total assets. Around 1% is a good bank |
| ROTCE | Net income ÷ tangible book: return on tangible common equity |
| NPA / assets | Non-performing assets ÷ total assets. Non-performing = loans no longer accruing interest + loans 90+ days past due and still accruing + foreclosed real estate, at the latest quarter. Under 1% is clean; over 2% is trouble |
| Texas ratio | Non-performing assets ÷ (tangible equity + loan-loss allowance). Under 25% is comfortable, over 50% worrying, near 100% dangerous |
| CRE / capital | Construction, multifamily and non-owner-occupied commercial property loans ÷ (equity + loan-loss allowance), from the banks' FDIC call reports (all of a holding company's banks added up). Regulators look harder above 300%, and above 100% for construction alone. United Fidelity Bank, closed in November 2026, was about 430% in June 2026, nearly all of it multifamily loans, while its bad-loan ratios still looked clean |
| Yield | Common dividends paid last fiscal year ÷ market value |

Stress alerts compare each bank's latest FDIC call report with the quarter before: bad loans up a percentage point or
more (or tripling past 1%), the Texas ratio crossing 50% or up 25 points, write-offs of 2%+ that also doubled, losses
of 1%+ of assets a year, tangible capital down 2 points (or below 5%) while losing money, deposits down 15%+ in a
quarter. Call reports are due about five weeks after each quarter ends. New alerts open a GitHub issue.

Listed banks are matched to their FDIC banks by holding company name; a few dozen don't match and show no CRE figure.
Bad-loan figures for the screen come from the totals holding companies tag in their SEC filings; non-accrual loans
must be reported for a pick. Still worth reading in the 10-Q: loans recently restructured for borrowers in trouble,
and unrealised losses on securities held to maturity.
"""
