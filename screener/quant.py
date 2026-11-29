"""Three mechanical screens and a red-flag score.

- Joel Greenblatt's Magic Formula ("The Little Book That Beats the Market", 2005): rank every company on earnings
  yield (operating profit / enterprise value) and on return on capital (operating profit / (net working capital +
  net fixed assets)); buy the best combined rank. Financials and utilities left out, as Greenblatt did.
- Joseph Piotroski's F-score ("Value Investing: The Use of Historical Financial Statement Information", 2000): nine
  pass/fail tests of profitability, balance-sheet strength and efficiency, this year against last. Built for cheap
  stocks: the screen keeps the cheapest fifth by book to market.
- Benjamin Graham's net-nets ("Security Analysis", "The Intelligent Investor"): companies selling for less than
  current assets minus all liabilities, which he bought at two thirds of that or less.
- Edward Altman's Z-score (1968): a bankruptcy-risk score from five balance-sheet ratios. Under 1.81 is the
  distress zone, over 2.99 safe. Built on manufacturers; read it loosely for others, and not at all for financials.
"""
from .fetch import get_json
from .screen import MIN_MCAP, _latest

SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"

NETNET_MIN_MCAP = 20e6  # net-nets are nearly all small; screened down to $20M
MAGIC_TOP = 30


def _at(frames, cik, date, tol=45):
    """Value on the balance sheet nearest a date, within tol days."""
    best = None
    for fr in frames:
        v = fr.get(cik)
        if v and abs((v["end"] - date).days) <= tol:
            if best is None or abs((v["end"] - date).days) < abs((best["end"] - date).days):
                best = v
    return best["val"] if best else None


def _val(frames, cik):
    v = _latest(frames, cik)
    return v["val"] if v else None


def _liabilities(f, cik, date=None):
    """Total liabilities; many filers don't tag the total, so fall back to assets minus equity."""
    if date is None:
        liab, assets, eq = _val(f["liabilities"], cik), _val(f["assets"], cik), _val(f["equity"], cik)
    else:
        liab = _at(f["liabilities"], cik, date)
        assets, eq = _at(f["assets"], cik, date), _at(f["equity_history"], cik, date)
    if liab is not None:
        return liab
    if assets is not None and eq is not None:
        return assets - eq
    return None


def analyze(r, f):
    cik, Y, mcap = r["cik"], r["fiscal_year"], r["mcap"]
    yearly = lambda key: {y: fr[cik]["val"] for y, fr in f[key].items() if cik in fr}
    ebit = yearly("oper_income")
    cash = _val(f["cash"], cik) or 0.0
    ac, lc = _val(f["assets_current"], cik), _val(f["liab_current"], cik)
    assets, ppe = _val(f["assets"], cik), _val(f["ppe"], cik)
    liab = _liabilities(f, cik)
    r["ebit"] = ebit.get(Y)

    # Magic Formula.
    r["mf_ey"] = r["mf_roc"] = None
    if r["ebit"] and r["ebit"] > 0 and ac is not None and lc is not None:
        ev = mcap + (r["debt"] or 0) - cash
        nwc = max(ac - cash - lc, 0)
        capital = nwc + (ppe or 0)
        if ev > 0:
            r["mf_ey"] = r["ebit"] / ev
        if capital > 0:
            r["mf_roc"] = r["ebit"] / capital
    # Last year's operating profit has to be repeatable: positive the year before too, and the last twelve months'
    # profit not collapsing. Otherwise one-off licensing deals and asset sales fill the top ranks.
    r["mf_eligible"] = (r["mf_ey"] is not None and r["mf_roc"] is not None and not r["financial"]
                        and (ebit.get(Y - 1) or 0) > 0 and r["earnings"] > 0 and "earnings falling" not in r["flags"]
                        # The formula assumes last year's profit is typical. Requiring no loss in the last 4-6 years
                        # keeps out boom-year companies (backtest 2021-2025: top 30 went from -3.2% to +1.4% a year
                        # against the average stock).
                        and r["all_profitable"]
                        and not r["reit"] and r["sector"] != "Utilities" and mcap >= MIN_MCAP
                        and "check data" not in r["flags"])

    # Net current asset value.
    r["ncav"] = (ac - liab) if ac is not None and liab is not None else None
    r["working_capital"] = (ac - lc) if ac is not None and lc is not None else None
    # Graham warned that losses eat the current assets a net-net's value rests on: count a year of the current loss.
    r["ncav_after_burn"] = r["ncav"] + min(r["earnings"], 0) if r["ncav"] is not None else None
    r["price_to_ncav"] = mcap / r["ncav"] if r["ncav"] and r["ncav"] > 0 else None

    # Altman Z (original). Needs every piece; financials don't fit it.
    r["z"] = None
    re = _val(f["retained"], cik)
    sales = yearly("revenue").get(Y)
    if not r["financial"] and None not in (ac, lc, assets, liab, re, r["ebit"], sales) and assets > 0 and liab > 0:
        r["z"] = (1.2 * (ac - lc) / assets + 1.4 * re / assets + 3.3 * r["ebit"] / assets
                  + 0.6 * mcap / liab + 1.0 * sales / assets)
    if r["z"] is not None and r["z"] < 1.81:
        r["flags"].append("distress (Z)")

    piotroski(r, f, yearly)
    return r


def piotroski(r, f, yearly):
    cik, Y = r["cik"], r["fiscal_year"]
    r["f_score"] = r["f_tests"] = None
    ends = {y: fr[cik]["end"] for y, fr in f["ni_annual"].items() if cik in fr}
    if r["financial"] or Y - 1 not in ends:
        return
    ni, ocf, rev, gp = yearly("ni_annual"), yearly("op_cash"), yearly("revenue"), yearly("gross_profit")
    sh = yearly("shares_diluted")
    bs = lambda key, y: _at(f[key], cik, ends[y]) if y in ends else None
    a0, a1, a2 = bs("assets", Y), bs("assets", Y - 1), bs("assets", Y - 2)  # year end Y, Y-1, Y-2

    tests = {}

    def test(name, *needed):
        def deco(fn):
            if all(x is not None for x in needed):
                tests[name] = bool(fn())
        return deco

    roa = lambda y, begin: ni[y] / begin if y in ni and begin else None
    roa0, roa1 = roa(Y, a1), roa(Y - 1, a2)
    test("ROA > 0", roa0)(lambda: roa0 > 0)
    test("cash flow > 0", ocf.get(Y))(lambda: ocf[Y] > 0)
    test("ROA up", roa0, roa1)(lambda: roa0 > roa1)
    test("cash flow > profit", ocf.get(Y), ni.get(Y))(lambda: ocf[Y] > ni[Y])
    if a0 and a1:
        d0, d1 = bs("debt_history", Y) or 0, bs("debt_history", Y - 1) or 0
        tests["leverage down"] = d0 / a0 <= d1 / a1
    ac0, lc0, ac1, lc1 = bs("assets_current", Y), bs("liab_current", Y), bs("assets_current", Y - 1), bs("liab_current", Y - 1)
    test("current ratio up", ac0, lc0, ac1, lc1)(lambda: lc0 > 0 and lc1 > 0 and ac0 / lc0 > ac1 / lc1)
    test("no new shares", sh.get(Y), sh.get(Y - 1))(lambda: sh[Y] <= sh[Y - 1] * 1.01)
    gm = lambda y: gp[y] / rev[y] if gp.get(y) and rev.get(y) else None
    gm0, gm1 = gm(Y), gm(Y - 1)
    test("gross margin up", gm0, gm1)(lambda: gm0 > gm1)
    at = lambda y, begin: rev[y] / begin if rev.get(y) and begin else None
    at0, at1 = at(Y, a1), at(Y - 1, a2)
    test("asset turnover up", at0, at1)(lambda: at0 > at1)

    if len(tests) >= 7:
        r["f_score"], r["f_tests"] = sum(tests.values()), len(tests)
        r["f_failed"] = [k for k, v in tests.items() if not v]


def rank_magic(results):
    """Greenblatt's ranking: rank on each measure (1 = best), add the ranks, lowest total wins."""
    pool = [r for r in results if r["mf_eligible"]]
    for key in ("mf_ey", "mf_roc"):
        for i, r in enumerate(sorted(pool, key=lambda r: -r[key]), 1):
            r[key + "_rank"] = i
    ordered = sorted(pool, key=lambda r: (r["mf_ey_rank"] + r["mf_roc_rank"], r["mf_ey_rank"]))
    for i, r in enumerate(ordered, 1):
        r["mf_rank"] = i
    for r in results:
        r.setdefault("mf_rank", None)
    return ordered


def cheap_fifth(results):
    """Book-to-market cutoff for the cheapest fifth of non-financial companies with positive book value."""
    bms = sorted(r["book_to_price"] for r in results if r["book_to_price"] and not r["financial"]
                 and r["mcap"] >= MIN_MCAP)
    return bms[int(len(bms) * 0.8)] if bms else None


def magic_pick(r):
    return r["mf_rank"] is not None and r["mf_rank"] <= MAGIC_TOP


def piotroski_pick(r, cutoff):
    return (r["f_score"] is not None and r["f_score"] >= 8 and cutoff is not None and r["mcap"] >= MIN_MCAP
            and (r["book_to_price"] or 0) >= cutoff and "check data" not in r["flags"])


CHINA = ("China", "Hong Kong", "Macau")


def netnet_problem(r):
    """Why a company that looks cheap against its current assets isn't a Graham net-net, or None.

    Graham bought going businesses selling below what their current assets would fetch, by the dozen. Today the same
    arithmetic mostly finds companies whose current assets won't reach shareholders: cash about to be spent on
    research, cash held in China, IPO money in a company with no record, or a lender's loan book."""
    if r["financial"] or r["reit"]:
        return "financial or REIT"
    if "check data" in r["flags"]:
        return "check data"
    if r.get("country") in CHINA or r.get("hq_country") in CHINA:
        # Capital controls and offshore holding structures: the cash often can't reach US shareholders.
        return "China-based"
    if r["years_of_data"] < 4:
        return "under 4 years of annual reports"
    if (r.get("revenue") or 0) < 10e6:
        return "under $10M of sales: not an operating business"
    if r["ncav_after_burn"] is None or r["ncav_after_burn"] <= 0:
        return "a year of losses would use up net current assets"
    wc = r["working_capital"]
    if (r["debt"] or 0) > 1.1 * max(wc or 0, 0):
        # The Intelligent Investor's rule for enterprising investors: debt no more than 110% of working capital.
        return "debt over 110% of working capital"
    return None


def add_headquarters(allres):
    """Nasdaq's country field is often the listing's, not the company's (iHuman shows as US; it's in Beijing). For
    net-net candidates only, read the business address from the company's SEC filings."""
    for r in allres:
        if r["price_to_ncav"] is None or r["price_to_ncav"] > 1.2 or r["mcap"] < NETNET_MIN_MCAP or r["financial"]:
            continue
        try:
            doc = get_json(SUBMISSIONS_URL.format(cik=r["cik"]), max_age_hours=24 * 30, sec=True)
            r["hq_country"] = (doc.get("addresses", {}).get("business") or {}).get("country") or ""
        except Exception:  # noqa: BLE001 - fall back to Nasdaq's country
            pass


def netnet_pick(r):
    """Price at most two thirds of net current asset value after a year of current losses, and no problem above."""
    return (r["price_to_ncav"] is not None and r["mcap"] >= NETNET_MIN_MCAP and netnet_problem(r) is None
            and r["mcap"] <= 2 / 3 * r["ncav_after_burn"])
