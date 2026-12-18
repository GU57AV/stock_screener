"""Backup market data for days when Nasdaq's stock screener doesn't answer.

Nasdaq supplies three things in one request: prices, market values and sectors. The backup rebuilds them:
- the listing: SEC's ticker list (the first ticker per company is its main common stock in nearly every case);
- prices and volumes: Yahoo Finance's chart API, one request per ticker;
- shares outstanding, for market value: the share count on the cover of each company's latest 10-K or 10-Q
  (SEC frames), or the balance-sheet count;
- sector and industry: the company's SEC industry (SIC) code, mapped to the sector names Nasdaq uses.

Companies that file 20-F annual reports, and ADRs generally, are left out on backup days: their share counts are in
home-market shares, which don't match the ADR price. So are the few whose filed share counts disagree with each other. Sector labels from SIC codes are close to
Nasdaq's, not identical, so a few classifications (cyclical, financial) can differ on backup days.
"""
import datetime as dt
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

from .fetch import CACHE_DIR, NotFound, get_json

CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=5d&interval=1d"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
SHARES_URL = "https://data.sec.gov/api/xbrl/frames/{tax}/{tag}/shares/{period}.json"
PROFILES = os.path.join(CACHE_DIR, "sec_profiles.json")
PROFILE_MAX_AGE_DAYS = 30


def _sector(sic):
    """(sector, industry override or None) in Nasdaq's terms, from a SIC code."""
    if sic in (6021, 6022, 6029):
        return "Finance", "Major Banks"
    if sic in (6035, 6036):
        return "Finance", "Savings Institutions"
    if sic == 6798:
        return "Real Estate", "Real Estate Investment Trusts"
    if 6500 <= sic <= 6599:
        return "Real Estate", None
    if 6000 <= sic <= 6799:
        return "Finance", None
    if 4900 <= sic <= 4999:
        return "Utilities", None
    if 4800 <= sic <= 4899:
        return "Telecommunications", None
    if sic in (1311, 1381, 1382, 1389, 2911, 2990, 4610, 4613, 4922, 4923, 5171, 5172) or 1300 <= sic <= 1399:
        return "Energy", None
    if 1000 <= sic <= 1499 or 2600 <= sic <= 2699 or 2800 <= sic <= 2829 or 2840 <= sic <= 2899 or 3300 <= sic <= 3399:
        return "Basic Materials", None
    if 2830 <= sic <= 2836 or 3840 <= sic <= 3851 or 8000 <= sic <= 8099 or sic == 8731:
        return "Health Care", None
    if 3570 <= sic <= 3579 or 3660 <= sic <= 3679 or 7370 <= sic <= 7379 or 3820 <= sic <= 3829:
        return "Technology", None
    if 100 <= sic <= 999 or 2000 <= sic <= 2199:
        return "Consumer Staples", None
    if 5000 <= sic <= 5999 or 7000 <= sic <= 7999 or 2200 <= sic <= 2399 or 3630 <= sic <= 3659 or 3711 <= sic <= 3716:
        return "Consumer Discretionary", None
    return "Industrials", None


def _load_profiles():
    if os.path.exists(PROFILES):
        with open(PROFILES, encoding="utf-8") as fh:
            return {int(k): v for k, v in json.load(fh).items()}
    return {}


def _profile(cik):
    """[sic, sic description, country of business address, files 20-F, fetched (YYYY-MM-DD)] from SEC."""
    doc = get_json(SUBMISSIONS_URL.format(cik=cik), max_age_hours=0, sec=True, cache=False)
    forms = set(doc.get("filings", {}).get("recent", {}).get("form", [])[:200])
    country = ((doc.get("addresses") or {}).get("business") or {}).get("country") or ""
    return [int(doc.get("sic") or 0), doc.get("sicDescription") or "", country,
            bool(forms & {"20-F", "20-F/A", "40-F"}) and not bool(forms & {"10-K", "10-K/A"}),
            dt.date.today().isoformat()]


def profiles(ciks, log=print):
    """SEC profile per company, refreshed after 30 days. First run: one SEC request per company (~10 minutes)."""
    have = _load_profiles()
    cutoff = (dt.date.today() - dt.timedelta(days=PROFILE_MAX_AGE_DAYS)).isoformat()
    todo = [c for c in ciks if c not in have or have[c][4] < cutoff]
    if todo:
        log(f"backup: SEC industry codes for {len(todo)} companies")
    for i, cik in enumerate(todo, 1):
        try:
            have[cik] = _profile(cik)
        except NotFound:
            continue
        except Exception:  # noqa: BLE001 - a missing profile just leaves the company out today
            continue
        if i % 500 == 0:
            _save(have)
    if todo:
        _save(have)
    return have


def _save(have):
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(PROFILES + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(have, fh)
    os.replace(PROFILES + ".tmp", PROFILES)


def _latest_by_cik(urls):
    out = {}
    for url in urls:  # newest first
        try:
            doc = get_json(url, max_age_hours=20, sec=True)
        except NotFound:
            continue
        for d in doc.get("data", []):
            if d["cik"] not in out and d["val"] > 0:
                out[d["cik"]] = d["val"]
    return out


def shares_outstanding(log=print):
    """{cik: shares}: the cover-page (or balance-sheet) count from the latest filings, checked against the income
    statement's average share count. Companies with several share classes report cover-page counts per class, which
    frames leave out, so for them the average is used. Where the two disagree by more than 3x, one was filed at the
    wrong scale, and the company is left out on backup days."""
    today = dt.date.today()
    periods = []
    y, q = today.year, (today.month - 1) // 3 + 1
    for _ in range(4):
        periods.append(f"CY{y}Q{q}I")
        y, q = (y - 1, 4) if q == 1 else (y, q - 1)
    cover = _latest_by_cik([SHARES_URL.format(tax=t, tag=g, period=p)
                            for t, g in (("dei", "EntityCommonStockSharesOutstanding"),
                                         ("us-gaap", "CommonStockSharesOutstanding"))
                            for p in periods])
    average = _latest_by_cik([SHARES_URL.format(tax="us-gaap", tag=g, period=p[:-1])
                              for p in periods
                              for g in ("WeightedAverageNumberOfSharesOutstandingBasic",
                                        "WeightedAverageNumberOfDilutedSharesOutstanding")])
    out = {}
    for cik in set(cover) | set(average):
        c, a = cover.get(cik), average.get(cik)
        if c and a and not 1 / 3 <= c / a <= 3:
            continue
        out[cik] = c or a
    log(f"backup: share counts for {len(out)} companies")
    return out


def _quote(sym):
    try:
        doc = get_json(CHART_URL.format(sym=sym), max_age_hours=6)
        meta = doc["chart"]["result"][0]["meta"]
    except Exception:  # noqa: BLE001
        return None
    price = meta.get("regularMarketPrice")
    if not price:
        return None
    return {"price": float(price), "volume": int(meta.get("regularMarketVolume") or 0),
            "name": meta.get("longName") or meta.get("shortName") or "", "time": meta.get("regularMarketTime")}


def load_market(log=print):
    """Same shape as data.load_market: {cik: {ticker, name, price, mcap, sector, industry, volume, cik, country,
    sec_name}}."""
    from .data import TICKERS_URL, _clean_name, is_common
    tick = get_json(TICKERS_URL, max_age_hours=20, sec=True)
    first, names = {}, {}
    for cik, name, ticker, exchange in tick["data"]:
        names.setdefault(cik, name or "")
        if exchange in ("NYSE", "Nasdaq", "CBOE") and ticker:
            first.setdefault(cik, []).append(ticker)
    shares = shares_outstanding(log)
    ciks = [c for c in first if c in shares]
    prof = profiles(ciks, log)
    ciks = [c for c in ciks if c in prof and not prof[c][3]]

    def one(cik):
        for sym in first[cik][:3]:
            q = _quote(sym)
            # ADRs: the price is per ADR but SEC's share count is in home-market shares, ratio unknown.
            if q and is_common(q["name"]) and "american depositary" not in q["name"].lower():
                return cik, sym, q
        return cik, None, None

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=6) as pool:
        quotes = list(pool.map(one, ciks))
    out = {}
    for cik, sym, q in quotes:
        if not q:
            continue
        sic, desc, country, _, _ = prof[cik]
        sector, industry = _sector(sic)
        out[cik] = {"ticker": sym, "name": _clean_name(q["name"] or names[cik]), "price": q["price"],
                    "mcap": q["price"] * shares[cik], "sector": sector, "industry": industry or desc.title(),
                    "volume": q["volume"], "cik": cik, "country": country or "United States",
                    "sec_name": names[cik]}
    log(f"backup: prices for {len(out)} of {len(ciks)} companies from Yahoo in {time.time() - t0:.0f}s")
    return out
