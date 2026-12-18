"""Peter Lynch's checks, from "One Up on Wall Street" (1989) and "Beating the Street" (1993).

- P/E against the growth rate (PEG): about 1 is fairly priced, 0.5 is a bargain, 2 is expensive.
- Dividend-adjusted: (growth % + dividend yield %) / P/E. Below 1 is poor, 1.5 is okay, 2 or more is what he wanted.
- Growth of 20-25% a year is the sweet spot; above ~50% rarely lasts, so it's flagged rather than rewarded.
- Little debt: long-term debt well under equity. Net cash (cash minus long-term debt) is a cushion.
- Inventories growing faster than sales are a warning sign.
- The six categories: slow growers, stalwarts, fast growers, cyclicals, turnarounds and asset plays.
  A low P/E on a cyclical often marks peak earnings, so cyclicals are listed but never picked.
"""
import datetime as dt
import math

CYCLICAL_WORDS = ("auto", "steel", "aluminum", "metal", "mining", "chemical", "airline", "air freight", "oil",
                  "gas", "coal", "homebuild", "home build", "paper", "forest", "tire", "rubber", "marine",
                  "shipping", "trucking", "railroad", "construction", "building materials", "semiconductor",
                  "precious", "agricultur", "fertilizer", "recreational vehicle", "industrial machinery",
                  "motor vehicle", "petroleum", "drilling", "lumber")

MIN_MCAP = 250e6


def _latest(frames, cik):
    """Newest value among several balance-sheet frames (oldest first)."""
    best = None
    for fr in frames:
        v = fr.get(cik)
        if v and (best is None or v["end"] >= best["end"]):
            best = v
    return best


def _ttm(cik, f, annual_y):
    """Trailing twelve months of net income from quarterly frames, filling a missing fourth quarter from the
    fiscal-year total. None if the last four quarters can't be put together."""
    qs = {}
    for fr in f["ni_quarter"].values():
        v = fr.get(cik)
        if v and v["start"]:
            qs[v["end"]] = v
    for fr in f["ni_annual"].values():
        a = fr.get(cik)
        if not a or not a["start"]:
            continue
        inside = [q for q in qs.values() if q["start"] >= a["start"] - dt.timedelta(days=7)
                  and q["end"] <= a["end"] + dt.timedelta(days=7)]
        if len(inside) == 3 and not any(abs((q["end"] - a["end"]).days) < 20 for q in inside):
            missing_start = max(q["end"] for q in inside) + dt.timedelta(days=1)
            qs[a["end"]] = {"val": a["val"] - sum(q["val"] for q in inside), "start": missing_start, "end": a["end"]}
    last4 = sorted(qs.values(), key=lambda q: q["end"])[-4:]
    if len(last4) < 4:
        return None, None
    for a, b in zip(last4, last4[1:]):
        if not 75 <= (b["end"] - a["end"]).days <= 105:
            return None, None
    if not 340 <= (last4[-1]["end"] - last4[0]["start"]).days <= 390:
        return None, None
    return sum(q["val"] for q in last4), last4[-1]["end"]


def _cagr(a, b, years):
    if a is None or b is None or a <= 0 or b <= 0:
        return None
    return (b / a) ** (1 / years) - 1


def analyze(company, f):
    """Lynch metrics for one company, or None if there isn't enough recent data."""
    cik = company["cik"]
    ni = {y: fr[cik]["val"] for y, fr in f["ni_annual"].items() if cik in fr}
    recent_years = [y for y in ni if y >= f["latest_year"]]
    if not recent_years:
        return None  # hasn't filed a recent annual report
    Y = max(recent_years)
    mcap = company["mcap"]

    ttm, ttm_end = _ttm(cik, f, Y)
    earnings = ttm if ttm is not None else ni[Y]
    r = dict(company)
    r.update(fiscal_year=Y, ni=ni[Y], ttm=ttm, ttm_end=ttm_end, earnings=earnings)
    r["pe"] = mcap / earnings if earnings > 0 else None

    g5 = _cagr(ni.get(Y - 5), ni[Y], 5)
    g3 = _cagr(ni.get(Y - 3), ni[Y], 3)
    # Conservative: the lower of the 3- and 5-year rates, so a recent slowdown or a one-off early dip isn't flattered.
    rates = [g for g in (g5, g3) if g is not None]
    r["g5"], r["g3"] = g5, g3
    r["growth"] = min(rates) if rates else None
    window = [ni[y] for y in range(Y - 5, Y + 1) if y in ni]
    r["years_of_data"] = len(window)
    r["all_profitable"] = len(window) >= 4 and all(v > 0 for v in window)

    rev = {y: fr[cik]["val"] for y, fr in f["revenue"].items() if cik in fr}
    r["sales_growth"] = (rev[Y] / rev[Y - 1] - 1) if rev.get(Y) and rev.get(Y - 1) and rev[Y - 1] > 0 else None
    r["revenue"] = rev.get(Y)
    r["sales_cagr3"] = _cagr(rev.get(Y - 3), rev.get(Y), 3)
    # Lynch asked where growth comes from. Profit can outgrow sales for a while (wider margins, buybacks, a rebound
    # from a bad year) but not for long, so the growth rate used is capped at three-year sales growth + 10 points.
    r["earnings_growth"] = r["growth"]
    if r["growth"] is not None and r["sales_cagr3"] is not None:
        r["growth"] = min(r["growth"], r["sales_cagr3"] + 0.10)

    div = f["dividends"].get(Y, {}).get(cik)
    r["yield"] = abs(div["val"]) / mcap if div else 0.0
    bb = f["buybacks"].get(Y, {}).get(cik)
    r["buyback_yield"] = abs(bb["val"]) / mcap if bb else 0.0

    ind = (company["industry"] + " " + company["sector"]).lower()
    r["reit"] = "real estate investment trust" in ind
    r["financial"] = company["sector"] == "Finance"
    # Cyclical = in a cyclical industry AND earnings that behave like it: a loss or a 30%+ fall in one year, or
    # growth of 20%+ a year (the upswing; a shipping line in a five-year boom never had a down year). The industry
    # names alone mislabel steady companies (Altria is in "Medicinal Chemicals", AutoZone sells auto parts).
    swung = (any(v <= 0 for v in window) or any(a > 0 and b < 0.7 * a for a, b in zip(window, window[1:]))
             or any(g is not None and g >= 0.20 for g in (g5, g3)))
    r["cyclical"] = any(w in ind.replace("medicinal chemicals", "") for w in CYCLICAL_WORDS) and swung

    eq = _latest(f["equity"], cik)
    debt = _latest(f["debt"], cik)
    cash = _latest(f["cash"], cik)
    sti = _latest(f["st_invest"], cik)
    r["equity"] = eq["val"] if eq else None
    r["debt"] = debt["val"] if debt else None
    r["debt_known"] = debt is not None
    debt_val = debt["val"] if debt else 0.0
    # A bank's cash is its depositors' money, so net cash means nothing for financials.
    r["net_cash"] = None
    if cash and not r["financial"]:
        r["net_cash"] = cash["val"] + (sti["val"] if sti else 0.0) - debt_val
    r["net_cash_pct"] = r["net_cash"] / mcap if r["net_cash"] is not None else None
    if eq and eq["val"] > 0:
        r["de"] = debt_val / eq["val"]
    else:
        r["de"] = None
    r["negative_equity"] = bool(eq and eq["val"] <= 0)
    r["book_to_price"] = eq["val"] / mcap if eq and eq["val"] > 0 else None

    inv_now = _latest(f["inventory"], cik)
    r["inventory_growth"] = None
    r["inventory"] = inv_now["val"] if inv_now else None
    if inv_now:
        for fr in f["inventory"]:
            old = fr.get(cik)
            if old and 340 <= (inv_now["end"] - old["end"]).days <= 390 and old["val"] > 0:
                r["inventory_growth"] = inv_now["val"] / old["val"] - 1

    # PEG and the dividend-adjusted ratio, on growth capped at 50% (Lynch distrusted anything faster).
    r["peg"] = r["div_adj"] = None
    if r["pe"] and r["growth"] is not None and r["growth"] > 0:
        g_pct = min(r["growth"], 0.5) * 100
        r["peg"] = r["pe"] / g_pct
        r["div_adj"] = (g_pct + r["yield"] * 100) / r["pe"]
    elif r["pe"] and r["yield"] > 0:
        r["div_adj"] = (max(r["growth"] or 0, 0) * 100 + r["yield"] * 100) / r["pe"]

    r["flags"] = flags(r)
    r["category"] = category(r, ni, Y)
    r["score"] = score(r)
    return r


def flags(r):
    out = []
    if r["pe"] is not None and r["pe"] < 2.5:
        # Almost always a currency mix-up (results in yuan or another currency tagged as dollars).
        out.append("check data")
    if r["growth"] is not None and r["growth"] > 0.5:
        out.append("growth >50%")
    if r["inventory_growth"] is not None and r["sales_growth"] is not None \
            and r["inventory_growth"] - r["sales_growth"] > 0.10:
        out.append("inventory > sales")
    if r["negative_equity"]:
        out.append("negative equity")
    if r["de"] is not None and r["de"] > 1 and not r["financial"]:
        out.append("high debt")
    if r["ttm"] is not None and r["ni"] > 0 and r["ttm"] < 0.85 * r["ni"]:
        out.append("earnings falling")
    if r["g5"] is not None and r["g3"] is not None and r["g3"] < r["g5"] - 0.05:
        out.append("slowing")
    if r["earnings_growth"] is not None and r["growth"] is not None and r["earnings_growth"] - r["growth"] > 0.05:
        out.append("growth > sales")
    return out


def inventory_matters(r):
    """Only when inventory is at least 5% of a year's sales (Microsoft's isn't)."""
    return bool(r["revenue"]) and r["inventory"] is not None and r["inventory"] >= 0.05 * r["revenue"]


def category(r, ni, Y):
    prior = [ni.get(Y - 1), ni.get(Y - 2)]
    if r["earnings"] > 0 and (ni[Y] <= 0 or any(v is not None and v <= 0 for v in prior)):
        return "turnaround"
    if r["cyclical"]:
        return "cyclical"
    if r["debt_known"] and r["net_cash_pct"] is not None and r["net_cash_pct"] >= 0.3 and r["earnings"] > 0:
        return "asset play"
    g = r["growth"]
    if g is None:
        return "other"
    if g >= 0.20:
        return "fast grower"
    if g >= 0.10:
        return "stalwart" if r["mcap"] >= 10e9 else "steady grower"
    return "slow grower"


def score(r):
    """0-100. The weights are a judgement call, not something Lynch published."""
    if not r["pe"] or r["pe"] <= 0:
        return 0
    s = 0
    da = r["div_adj"] or 0
    s += 30 if da >= 2 else 22 if da >= 1.5 else 12 if da >= 1 else 4 if da >= 0.75 else 0
    g = r["growth"]
    if g is not None:
        s += 15 if 0.15 <= g <= 0.30 else 10 if 0.10 <= g <= 0.50 else 4 if g > 0.05 else 0
    if r["financial"]:
        s += 15  # not judged on debt; they're ranked among themselves
    elif r["de"] is not None:
        s += 15 if r["de"] < 0.25 else 10 if r["de"] < 0.5 else 4 if r["de"] < 1 else 0
    nc = r["net_cash_pct"]
    if nc is not None and nc > 0:
        s += (10 if nc >= 0.15 else 5) if r["debt_known"] else 5
    if r["all_profitable"]:
        s += 10
    if r["buyback_yield"] >= 0.02:
        s += 5
    if r["inventory_growth"] is not None and r["sales_growth"] is not None and inventory_matters(r):
        s += 5 if r["inventory_growth"] <= r["sales_growth"] + 0.10 else -10
    for bad in ("growth >50%", "earnings falling", "negative equity"):
        if bad in r["flags"]:
            s -= 8
    if r["pe"] > 40:
        s -= 10
    return max(0, min(100, s))


def is_pick(r, financials=False):
    """The core Lynch screen: a growing, consistently profitable, lightly indebted company at a PEG of 1 or less.
    Banks, insurers and other financials are screened separately (financials=True): debt and cash mean something
    else there."""
    if r["financial"] != financials or "check data" in r["flags"]:
        return False
    return (r["mcap"] >= MIN_MCAP and r["peg"] is not None and r["peg"] <= 1.0
            and r["growth"] is not None and 0.10 <= r["growth"] <= 0.50
            and r["all_profitable"] and not r["cyclical"] and not r["reit"]
            and (r["financial"] or (r["de"] is not None and r["de"] <= 0.5))
            and "inventory > sales" not in r["flags"] and "earnings falling" not in r["flags"])


def run(market, f, min_mcap=MIN_MCAP):
    out = []
    for c in market.values():
        if c["mcap"] < min_mcap:
            continue
        r = analyze(c, f)
        if r:
            out.append(r)
    return out


def fmt_pct(x, digits=0):
    return "" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x * 100:.{digits}f}%"
