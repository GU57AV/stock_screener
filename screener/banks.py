"""Banks at a discount to tangible book value: Peter Lynch's checklist for savings banks ("Beating the Street",
1993), with today's names for his measures.

Lynch bought well-run savings banks and small commercial banks that traded below book value, because a bank's book
is mostly loans and securities that are worth roughly what the books say, unlike a factory's. His checks: price
below book, equity at least 5.5% of assets (he liked 7%+), return on assets around 1%, a low P/E, and few bad loans.
Here "book" is tangible book: equity minus goodwill, other intangibles and preferred stock, the part common
shareholders could actually claim.

Bad loans: non-performing assets (loans no longer accruing interest, loans 90+ days past due, foreclosed real estate)
as a share of total assets, and the Texas ratio, non-performing assets / (tangible equity + loan-loss allowance), the
measure that flagged failing Texas banks in the 1980s: near 100% means the bad assets could wipe out the cushion.

From the banks' own FDIC call reports (see fdic.py): commercial real estate concentration, over 300% of capital is
out (regulators' threshold for closer scrutiny), and quarter-on-quarter stress alerts, any of which rule a bank out.
"""
from .screen import _latest

BANK_INDUSTRIES = ("Major Banks", "Savings Institutions", "Banks", "Commercial Banks")
BANK_MIN_MCAP = 100e6  # Lynch's savings banks were small; screened down to $100M


def _val(frames, cik):
    v = _latest(frames, cik)
    return v["val"] if v else 0.0


def is_bank(r):
    return r["sector"] == "Finance" and r["industry"] in BANK_INDUSTRIES


def analyze(r, f):
    r["bank"] = is_bank(r)
    r["tbv"] = r["p_tbv"] = r["tce_ratio"] = r["roa"] = r["rotce"] = None
    r["npa"] = r["npa_ratio"] = r["texas"] = None
    if not r["bank"] or not r["equity"]:
        return r
    cik = r["cik"]
    assets = _latest(f["assets"], cik)
    if not assets or assets["val"] <= 0:
        return r
    # Goodwill plus other intangibles: the combined figure when the bank reports one at least as recent as the
    # separate ones (many do, quarterly), otherwise the two added up.
    combined, gw = _latest(f["intangibles_all"], cik), _latest(f["goodwill"], cik)
    if combined and (gw is None or combined["end"] >= gw["end"]):
        intangible = combined["val"]
    else:
        intangible = _val(f["goodwill"], cik) + _val(f["intangibles"], cik)
    pref = _latest(f["preferred"], cik)
    pays_pref = any((fr.get(cik) or {}).get("val", 0) > 0 for y, fr in f["pref_dividends"].items()
                    if y >= r["fiscal_year"] - 1)
    r["pref_unknown"] = pref is None and pays_pref
    tce = r["equity"] - intangible - (pref["val"] if pref else 0.0)
    tangible_assets = assets["val"] - intangible
    if tce <= 0 or tangible_assets <= 0:
        return r
    r["tbv"] = tce
    r["p_tbv"] = r["mcap"] / tce
    r["tce_ratio"] = tce / tangible_assets
    r["roa"] = r["earnings"] / assets["val"]
    r["rotce"] = r["earnings"] / tce

    # Non-accrual loans must be reported; 90-day past-due loans and foreclosed property count as zero when absent
    # (banks often leave out a zero line, or report it only by loan type).
    nonaccrual = _latest(f["nonaccrual"], cik)
    if nonaccrual:
        r["npa"] = nonaccrual["val"] + _val(f["past_due_90"], cik) + _val(f["foreclosed"], cik)
        r["npa_ratio"] = r["npa"] / assets["val"]
        r["texas"] = r["npa"] / (tce + _val(f["loan_allowance"], cik))
    return r


def problem(r):
    """Why a bank selling cheaply against tangible book fails Lynch's other checks, or None."""
    if r.get("fdic_alerts"):
        return "stress alert: " + "; ".join(r["fdic_alerts"])
    if (r.get("cre_conc") or 0) > 3:
        return f"commercial real estate loans {r['cre_conc']:.0%} of capital (over 300%)"
    if (r.get("cons_conc") or 0) > 1:
        return f"construction loans {r['cons_conc']:.0%} of capital (over 100%)"
    if r.get("pref_unknown"):
        return "pays preferred dividends but reports no preferred balance: check tangible book by hand"
    if r["npa"] is None:
        return "no non-accrual loan total reported: check bad loans by hand"
    if r["npa_ratio"] > 0.02:
        return "non-performing assets over 2% of assets"
    if r["texas"] > 0.5:
        return "Texas ratio over 50%"
    if r["tce_ratio"] < 0.07:
        return "thin capital (tangible equity under 7% of assets)"
    if r["roa"] < 0.008:
        return "low return on assets (under 0.8%)"
    if not r["all_profitable"]:
        return "a loss in the last 4-6 years"
    if not r["pe"] or r["pe"] > 15:
        return "P/E over 15"
    if "check data" in r["flags"]:
        return "check data"
    return None


def pick(r):
    """Price at most tangible book, and every check above passed."""
    return (r.get("bank") and r["p_tbv"] is not None and r["mcap"] >= BANK_MIN_MCAP and r["p_tbv"] <= 1.0
            and problem(r) is None)
