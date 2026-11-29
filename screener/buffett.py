"""Warren Buffett and Charlie Munger's checks, from Berkshire Hathaway's shareholder letters and Munger's talks.

- A durable competitive advantage shows up as high returns on equity, year after year, without much debt.
- Steady, rising earnings: no losses, and more profit than five years ago.
- Real cash: "owner earnings" (operating cash flow minus capital spending, a proxy for Buffett's 1986 definition)
  should match reported profit, and the business shouldn't have to pour its earnings back into plant to stand still.
- Debt it could pay off from a few years' earnings, and high returns on all capital, not just on a sliver of equity.
- No commodity businesses: Buffett's "terrible businesses" have no pricing power, and five good years in shipping or
  homebuilding can be the top of a cycle.
- Gross margins that are high and stable: pricing power.
- "A wonderful company at a fair price": owner earnings as a yield on the market value, set against the 10-year
  Treasury, which Buffett used as the yardstick for any investment.

Not automatable, and the more important half: whether you understand the business, whether the moat will last and
whether management is honest and able.
"""
import statistics

from .screen import MIN_MCAP


def _equity_at(f, cik, date):
    """Shareholders' equity on the balance sheet closest to a date (within 45 days)."""
    best = None
    for fr in f["equity_history"]:
        v = fr.get(cik)
        if v and abs((v["end"] - date).days) <= 45:
            if best is None or abs((v["end"] - date).days) < abs((best["end"] - date).days):
                best = v
    return best["val"] if best else None


def analyze(r, f, treasury):
    """Add Buffett-Munger metrics to a row that screen.analyze already filled in."""
    cik, Y, mcap = r["cik"], r["fiscal_year"], r["mcap"]
    yearly = lambda key: {y: fr[cik]["val"] for y, fr in f[key].items() if cik in fr}
    ni_fr = {y: fr[cik] for y, fr in f["ni_annual"].items() if cik in fr}
    ocf, capex, rev, gp = yearly("op_cash"), yearly("capex"), yearly("revenue"), yearly("gross_profit")
    years5 = [y for y in range(Y - 4, Y + 1)]

    # Return on equity in each of the last five fiscal years: profit / equity at that year's end.
    roes = []
    for y in years5:
        if y in ni_fr:
            eq = _equity_at(f, cik, ni_fr[y]["end"])
            if eq and eq > 0:
                roes.append(ni_fr[y]["val"] / eq)
    r["roe_years"] = len(roes)
    r["roe_avg"] = statistics.mean(roes) if len(roes) >= 3 else None
    r["roe_min"] = min(roes) if len(roes) >= 3 else None
    # Buyback-heavy companies can have negative equity; fall back to return on equity plus debt.
    cap = (r["equity"] or 0) + (r["debt"] or 0)
    r["roc"] = r["ni"] / cap if cap > 0 else None

    ni = {y: v["val"] for y, v in ni_fr.items()}
    window = [ni[y] for y in range(Y - 5, Y + 1) if y in ni]
    r["down_years"] = sum(1 for a, b in zip(window, window[1:]) if b < a)

    # Owner earnings, averaged over up to three years to smooth out lumpy capital spending.
    oe = [(ocf[y] - abs(capex.get(y, 0)), ni.get(y), ocf[y], abs(capex.get(y, 0)))
          for y in range(Y - 2, Y + 1) if y in ocf]
    if oe:
        r["owner_earnings"] = statistics.mean(o[0] for o in oe)
        total_ni = sum(o[1] for o in oe if o[1] is not None)
        total_ocf = sum(o[2] for o in oe)
        r["fcf_conversion"] = sum(o[0] for o in oe) / total_ni if total_ni > 0 else None
        r["capex_ratio"] = sum(o[3] for o in oe) / total_ocf if total_ocf > 0 else None
    else:
        r["owner_earnings"] = r["fcf_conversion"] = r["capex_ratio"] = None
    r["oe_yield"] = r["owner_earnings"] / mcap if r["owner_earnings"] is not None else None
    r["earnings_yield"] = 1 / r["pe"] if r["pe"] else None

    margins = [gp[y] / rev[y] for y in years5 if gp.get(y) and rev.get(y) and rev[y] > 0]
    r["gross_margin"] = margins[-1] if margins else None
    r["margin_range"] = (max(margins) - min(margins)) if len(margins) >= 3 else None

    # No debt figure reported is taken as no debt, shown as "0?" like the Lynch page.
    r["debt_years"] = (r["debt"] or 0) / r["ni"] if r["ni"] > 0 else None
    r["treasury"] = treasury
    r["bm_score"] = score(r)
    return r


def _returns(r):
    """ROE average and floor, or return on capital where equity has been bought back to below zero."""
    if r["roe_avg"] is not None:
        return r["roe_avg"], r["roe_min"]
    if r["negative_equity"] and r["roc"] is not None:
        return r["roc"], r["roc"]
    return None, None


def score(r):
    """0-100. Weights are a judgement call."""
    if r["ni"] <= 0 or r["earnings"] <= 0:
        return 0
    s = 0
    avg, low = _returns(r)
    if avg is not None:
        s += 20 if avg >= 0.20 else 14 if avg >= 0.15 else 7 if avg >= 0.12 else 0
        s += 10 if low >= 0.15 else 5 if low >= 0.10 else 0
    if r["all_profitable"]:
        s += 8
    g5 = r["g5"]
    if g5 is not None:
        s += 7 if g5 >= 0.07 else 3 if g5 >= 0.03 else 0
    if r["financial"]:
        s += 5 + 5 + 6  # cash flow, capital spending and debt don't apply to banks and insurers
    else:
        c = r["fcf_conversion"]
        if c is not None:
            s += 10 if c >= 0.8 else 5 if c >= 0.6 else 0
        k = r["capex_ratio"]
        if k is not None:
            s += 10 if k <= 0.25 else 5 if k <= 0.5 else 0
        d = r["debt_years"]
        if d is not None:
            s += 10 if d <= 2 else 6 if d <= 4 else 2 if d <= 6 else 0
    if r["gross_margin"] is not None and r["gross_margin"] >= 0.40 \
            and r["margin_range"] is not None and r["margin_range"] <= 0.10:
        s += 5
    if r["buyback_yield"] >= 0.01:
        s += 5
    # Price: owner earnings yield (earnings yield for financials) against the 10-year Treasury.
    y = r["earnings_yield"] if r["financial"] else r["oe_yield"]
    t = r["treasury"]
    if y is not None:
        s += 15 if y >= t else 10 if y >= 0.75 * t else 5 if y >= 0.5 * t else 0
    if r["pe"] and r["pe"] > 35:
        s -= 10
    if r["down_years"] >= 3:
        s -= 5
    return max(0, min(100, s))


def is_pick(r, allow_cyclical=False):
    """High, steady returns on equity; never a loss; cash earnings that match the reported ones; light capital
    needs; debt payable from four years' profit; and a price that leaves the owner earnings yield within sight of
    the Treasury yield."""
    if r["mcap"] < MIN_MCAP or r["reit"] or r["ni"] <= 0 or r["earnings"] <= 0 or "check data" in r["flags"]:
        return False
    avg, low = _returns(r)
    if avg is None or avg < 0.15 or low < 0.10 or not r["all_profitable"]:
        return False
    if r["g5"] is None or r["g5"] < 0 or not r["pe"] or r["pe"] > 30:
        return False
    if r["financial"]:
        return r["earnings_yield"] >= 0.75 * r["treasury"]
    # Commodity and boom-bust businesses: five good years can be the top of a cycle, not a moat.
    if r["cyclical"] and not allow_cyclical:
        return False
    # High return on equity from a sliver of equity (buybacks, debt) isn't the same as a high-return business:
    # return on all the capital, equity plus long-term debt, has to clear 12% too.
    if r["roc"] is None or r["roc"] < 0.12:
        return False
    return (r["fcf_conversion"] is not None and r["fcf_conversion"] >= 0.7
            and r["capex_ratio"] is not None and r["capex_ratio"] <= 0.5
            and r["debt_years"] is not None and r["debt_years"] <= 4
            and r["oe_yield"] is not None and r["oe_yield"] >= 0.6 * r["treasury"])
