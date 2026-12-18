"""Load fundamentals from SEC XBRL "frames" and prices from the Nasdaq stock screener.

A frame is one reported value per company for one calendar period (CY2025 = a fiscal year that mostly falls in 2025,
CY2026Q3 = a quarter, CY2026Q3I = a balance-sheet date). About 60 frame requests cover every US-GAAP filer, so there is
no per-company crawling. Foreign companies that file under IFRS don't appear and drop out of the screen.

Everything is in dollars (net income, market cap, dividends paid), never per share, so stock splits can't distort it.
"""
import datetime as dt
import os
import re

from .fetch import NotFound, get_json

FRAME_URL = "https://data.sec.gov/api/xbrl/frames/us-gaap/{tag}/{unit}/{period}.json"
TICKERS_URL = "https://www.sec.gov/files/company_tickers_exchange.json"
NASDAQ_URL = "https://api.nasdaq.com/api/screener/stocks?tableonly=true&download=true"

# First tag that has a value wins, per company and period.
NET_INCOME = ["NetIncomeLoss", "NetIncomeLossAvailableToCommonStockholdersBasic", "ProfitLoss"]
REVENUE = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
           "RevenueFromContractWithCustomerIncludingAssessedTax"]
DIVIDENDS = ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"]
BUYBACKS = ["PaymentsForRepurchaseOfCommonStock"]
EQUITY = ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]
LT_DEBT = ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "LongTermDebt",
           "LongTermNotesPayable", "ConvertibleNotesPayable"]
CASH = ["CashAndCashEquivalentsAtCarryingValue",
        "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"]
ST_INVEST = ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"]
INVENTORY = ["InventoryNet"]
OP_CASH = ["NetCashProvidedByUsedInOperatingActivities",
           "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"]
CAPEX = ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"]
GROSS_PROFIT = ["GrossProfit"]
OPER_INCOME = ["OperatingIncomeLoss"]
SHARES_DILUTED = ["WeightedAverageNumberOfDilutedSharesOutstanding"]
ASSETS = ["Assets"]
ASSETS_CURRENT = ["AssetsCurrent"]
LIAB_CURRENT = ["LiabilitiesCurrent"]
LIABILITIES = ["Liabilities"]
PPE = ["PropertyPlantAndEquipmentNet"]
RETAINED = ["RetainedEarningsAccumulatedDeficit"]
LT_DEBT_HISTORY = ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "LongTermDebt"]

TREASURY_URL = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
                "{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv")
TREASURY_FALLBACK = 0.045


def _parse_date(s):
    return dt.date.fromisoformat(s)


def frame(tag, period, unit="USD"):
    """{cik: {"val", "start", "end"}} for one tag and period; {} if SEC has no such frame (yet)."""
    this_year = dt.date.today().year
    year = int(period[2:6])
    # Frames for periods two or more years back hardly change; keep them a month.
    max_age = 24 * 30 if year <= this_year - 2 else 20
    try:
        doc = get_json(FRAME_URL.format(tag=tag, unit=unit, period=period), max_age_hours=max_age, sec=True)
    except NotFound:
        return {}
    out = {}
    for d in doc.get("data", []):
        out[d["cik"]] = {
            "val": d["val"],
            "start": _parse_date(d["start"]) if d.get("start") else None,
            "end": _parse_date(d["end"]),
        }
    return out


def merged(tags, period, unit="USD"):
    out = {}
    for tag in tags:
        for cik, v in frame(tag, period, unit).items():
            out.setdefault(cik, v)
    return out


def periods(today=None):
    """The calendar years and quarters to ask for, given today's date."""
    today = today or dt.date.today()
    # By April nearly every calendar-year company has filed last year's 10-K.
    latest = today.year - 1 if today.month >= 4 else today.year - 2
    years = list(range(latest - 5, latest + 2))  # +1 catches fiscal years that already ended this year
    quarters = []
    y, q = latest - 5, 1
    while True:
        q_end = dt.date(y, 3 * q, 1) + dt.timedelta(days=31)
        q_end = q_end.replace(day=1) - dt.timedelta(days=1)
        if (today - q_end).days < 25:  # nothing filed yet
            break
        quarters.append((y, q))
        y, q = (y + 1, 1) if q == 4 else (y, q + 1)
    return latest, years, quarters


def load_fundamentals(log=print, as_of=None):
    """All the frames the screens use. With as_of (a past date, for the backtest), only figures a reader could have
    had by then: fiscal years that ended 75+ days before, quarters 50+ days before (the SEC filing deadlines)."""
    latest, years, quarters = periods(as_of)
    log(f"SEC frames: years {years[0]}-{years[-1]}, quarters {quarters[0]}..{quarters[-1]}")
    f = {"latest_year": latest}
    f["ni_annual"] = {y: merged(NET_INCOME, f"CY{y}") for y in years}
    f["ni_quarter"] = {yq: merged(NET_INCOME, f"CY{yq[0]}Q{yq[1]}") for yq in quarters if yq[0] >= latest}
    f["revenue"] = {y: merged(REVENUE, f"CY{y}") for y in years}
    f["op_cash"] = {y: merged(OP_CASH, f"CY{y}") for y in years}
    f["capex"] = {y: merged(CAPEX, f"CY{y}") for y in years}
    f["gross_profit"] = {y: merged(GROSS_PROFIT, f"CY{y}") for y in years}
    f["dividends"] = {y: merged(DIVIDENDS, f"CY{y}") for y in years[-3:]}
    f["buybacks"] = {y: merged(BUYBACKS, f"CY{y}") for y in years[-3:]}
    all_inst = [f"CY{y}Q{q}I" for y, q in quarters]
    inst = [f"CY{y}Q{q}I" for y, q in quarters if y >= latest]
    f["inventory"] = [merged(INVENTORY, p) for p in inst]
    # Equity at every quarter-end back six years, for return on equity at each fiscal year end.
    f["equity_history"] = [merged(EQUITY, p) for p in all_inst]
    # Balance sheets at every quarter-end of the last three years: the latest one for the Magic Formula, net-nets
    # and Altman Z, and the last two fiscal year ends for the Piotroski score.
    recent3 = [f"CY{y}Q{q}I" for y, q in quarters if y >= latest - 2]
    for key, tags in (("assets", ASSETS), ("assets_current", ASSETS_CURRENT), ("liab_current", LIAB_CURRENT),
                      ("liabilities", LIABILITIES), ("ppe", PPE), ("retained", RETAINED),
                      ("debt_history", LT_DEBT_HISTORY)):
        f[key] = [merged(tags, p) for p in recent3]
    f["oper_income"] = {y: merged(OPER_INCOME, f"CY{y}") for y in years[-4:]}
    f["shares_diluted"] = {y: merged(SHARES_DILUTED, f"CY{y}", unit="shares") for y in years[-4:]}
    recent = inst[-3:]  # latest balance sheet: newest of the last three quarter-ends
    f["equity"] = [merged(EQUITY, p) for p in recent]
    f["debt"] = [merged(LT_DEBT, p) for p in recent]
    f["cash"] = [merged(CASH, p) for p in recent]
    f["st_invest"] = [merged(ST_INVEST, p) for p in recent]
    # For tangible book value (the bank screen): goodwill, other intangibles and preferred stock. Five quarters back,
    # because many banks report goodwill on its own only in the annual report (and a combined figure each quarter).
    recent5 = inst[-5:]
    f["goodwill"] = [merged(["Goodwill"], p) for p in recent5]
    f["intangibles"] = [merged(["IntangibleAssetsNetExcludingGoodwill", "FiniteLivedIntangibleAssetsNet"], p)
                        for p in recent5]
    f["intangibles_all"] = [merged(["IntangibleAssetsNetIncludingGoodwill", "GoodwillAndIntangibleAssetsNet"], p)
                            for p in recent5]
    # Bad loans (the bank screen): non-accrual loans, loans 90+ days past due still accruing, foreclosed real estate,
    # and the loan-loss allowance. Two tag generations each: the "ExcludingAccruedInterest" names came with the
    # 2020 credit-loss accounting standard (CECL).
    f["nonaccrual"] = [merged(["FinancingReceivableExcludingAccruedInterestNonaccrual",
                               "FinancingReceivableRecordedInvestmentNonaccrualStatus"], p) for p in recent5]
    f["past_due_90"] = [merged(["FinancingReceivableExcludingAccruedInterest90DaysOrMorePastDueStillAccruing",
                                "FinancingReceivableRecordedInvestment90DaysPastDueAndStillAccruing"], p)
                        for p in recent5]
    f["foreclosed"] = [merged(["OtherRealEstateAndForeclosedAssets", "RealEstateAcquiredThroughForeclosure",
                               "OtherRealEstate", "ForeclosedAssets"], p) for p in recent5]
    f["loan_allowance"] = [merged(["FinancingReceivableAllowanceForCreditLossExcludingAccruedInterest",
                                   "FinancingReceivableAllowanceForCreditLosses"], p) for p in recent5]
    f["preferred"] = [merged(["PreferredStockValue", "PreferredStockValueOutstanding",
                              "PreferredStockIncludingAdditionalPaidInCapitalNetOfDiscount"], p) for p in inst]
    # Preferred dividends paid: a sign of preferred stock even where its balance isn't reported as a figure.
    f["pref_dividends"] = {y: merged(["PreferredStockDividendsIncomeStatementImpact", "DividendsPreferredStock"],
                                     f"CY{y}") for y in years[-3:]}
    if as_of:
        _cut(f, as_of)
    return f


ANNUAL_KEYS = ("ni_annual", "revenue", "dividends", "buybacks", "op_cash", "capex", "gross_profit", "oper_income",
               "shares_diluted", "pref_dividends")


def _cut(f, as_of):
    """Drop anything not yet filed by as_of. Frames give period end dates, not filing dates, so this goes by the
    deadlines; restated figures from later filings can still slip through."""
    annual_cut = as_of - dt.timedelta(days=75)
    quarter_cut = as_of - dt.timedelta(days=50)
    keep = lambda fr, cut: {c: v for c, v in fr.items() if v["end"] <= cut}
    for key in list(f):
        val = f[key]
        if isinstance(val, dict):
            cut = annual_cut if key in ANNUAL_KEYS else quarter_cut
            f[key] = {k: keep(fr, cut) for k, fr in val.items()}
        elif isinstance(val, list):
            f[key] = [keep(fr, quarter_cut) for fr in val]


def treasury_10y(log=print, as_of=None):
    """10-year Treasury yield (a fraction) on the latest day up to as_of (default: today), or a fallback if the
    Treasury site doesn't answer."""
    today = as_of or dt.date.today()
    for y in (today.year, today.year - 1):
        try:
            text = get_json(TREASURY_URL.format(y=y), max_age_hours=6, text=True)
        except NotFound:
            continue
        except Exception as e:  # noqa: BLE001 - any failure means use the fallback
            log(f"Treasury yield unavailable ({e})")
            break
        lines = text.strip().splitlines()
        head = [h.strip('"') for h in lines[0].split(",")]
        rows = [ln.split(",") for ln in lines[1:]]
        rows = [r for r in rows if dt.datetime.strptime(r[0], "%m/%d/%Y").date() <= today]
        if not rows:
            continue
        row = rows[0]
        try:
            return float(row[head.index("10 Yr")]) / 100, row[0]
        except (ValueError, IndexError):
            break
    return TREASURY_FALLBACK, "fallback"


PRICE_SOURCE = "Nasdaq closing prices"


def load_market(log=print):
    """Nasdaq's screener, or the backup (Yahoo prices, SEC share counts and industry codes) if Nasdaq doesn't answer."""
    global PRICE_SOURCE
    try:
        return _load_nasdaq(log)
    except Exception as e:  # noqa: BLE001 - any failure means use the backup
        log(f"Nasdaq screener unavailable ({type(e).__name__}: {e}); using the backup")
    from . import backup
    PRICE_SOURCE = ("Yahoo Finance prices (backup: Nasdaq's data didn't answer today; market values from SEC share counts "
                    "and sectors from SEC industry codes, so a few figures are off, mostly companies with several share "
                    "classes, and ADRs are left out)")
    return backup.load_market(log)


def _load_nasdaq(log=print):
    """One row per company: {cik: {ticker, name, price, mcap, sector, industry, volume}}."""
    tick = get_json(TICKERS_URL, max_age_hours=20, sec=True)
    cik_of, sec_names = {}, {}
    for cik, name, ticker, exchange in tick["data"]:
        sec_names.setdefault(cik, name or "")
        if exchange in ("NYSE", "Nasdaq", "CBOE") and ticker:
            cik_of[ticker.upper().replace(".", "-").replace("/", "-")] = cik

    doc = get_json(NASDAQ_URL, max_age_hours=1, retries=int(os.environ.get("NASDAQ_RETRIES", "2")))
    rows = doc["data"]["rows"]
    log(f"Nasdaq screener: {len(rows)} listings; SEC tickers: {len(cik_of)}")
    best = {}
    for r in rows:
        sym = r["symbol"].strip().upper().replace("/", "-").replace(".", "-")
        cik = cik_of.get(sym)
        try:
            mcap = float(r["marketCap"] or 0)
            price = float(r["lastsale"].replace("$", "").replace(",", ""))
            vol = int(r["volume"] or 0)
        except (ValueError, AttributeError):
            continue
        if not cik or mcap <= 0 or not is_common(r["name"]):
            continue
        row = {"ticker": r["symbol"].strip(), "name": _clean_name(r["name"]), "price": price, "mcap": mcap,
               "sector": r.get("sector") or "", "industry": r.get("industry") or "", "volume": vol, "cik": cik,
               "country": r.get("country") or "", "sec_name": sec_names.get(cik, "")}
        # Several share classes per company: keep the most traded one (market cap is company-wide either way).
        if cik not in best or vol > best[cik]["volume"]:
            best[cik] = row
    return best


# Listings that aren't a claim on the common equity: their price and "market cap" say nothing about the company's
# value. Foreign ADRs and partnership units are kept; fractional depositary shares of preferred stock are not.
_NOT_COMMON = re.compile(r"preferred|\bwarrants?\b|\brights?\b|\bnotes?\b|debentures?|\bbonds?\b|subordinated|"
                         r"depositary shares? each representing an? (1/|one-|fractional)|\d(\.\d+)?% ", re.I)
_UNITS_OK = re.compile(r"(common|partnership|trust|l\.?p\.?)\s+units", re.I)


def is_common(name):
    """True for common stock, ordinary shares, ADRs and partnership units; False for preferred stock, notes,
    warrants, rights, and blank-check (SPAC) units."""
    if re.search(r"\bwarrants?\b", name, re.I):
        return False
    if re.search(r"american depositary|\bADRs?\b", name, re.I):
        return True  # a foreign company's main listing, whatever its home shares are called
    if re.search(r"common (stock|shares|units)|ordinary shares|capital stock|units representing limited partner",
                 name, re.I) and not re.search(r"\bwarrants?\b|\brights?\b", name, re.I):
        return True  # says what it is ("Preferred Bank Common Stock" is a bank's common stock)
    if _NOT_COMMON.search(name):
        return False
    if re.search(r"\bunits?\b", name, re.I) and not _UNITS_OK.search(name):
        return False
    return True


def _clean_name(name):
    for suffix in (" Class A Common Stock", " Class A Ordinary Shares", " Common Stock", " Ordinary Shares",
                   " Common Shares", " Class A"):
        i = name.find(suffix)
        if i > 0:
            name = name[:i]
    return name.strip()
