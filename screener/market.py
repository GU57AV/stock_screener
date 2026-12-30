"""Market data: every listed company's price, market value, sector and industry, from free sources.

- The listing: SEC's ticker list (the first ticker per company is its main common stock in nearly every case).
- Prices and volumes: Yahoo Finance's chart API, one request per ticker.
- Shares outstanding: the share count on the cover of each company's latest report. SEC's bulk "frames" cover the
  simple cases. Companies with several share classes, foreign companies and any whose bulk figures disagree are read
  from the report itself: classes are added up (each at its own price where it has its own ticker, so Berkshire's A
  and B shares both count properly), and an ADR's price is matched to the number of home shares it stands for.
- Sector and industry: the company's SEC industry (SIC) code, mapped to familiar sector names.

A company whose share count or ADR ratio can't be established is left out rather than guessed at.
"""
import datetime as dt
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

from .fetch import CACHE_DIR, NotFound, get_json, get_sec_bytes

CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=1y&interval=1mo&events=split"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
SHARES_URL = "https://data.sec.gov/api/xbrl/frames/{tax}/{tag}/shares/{period}.json"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"
PROFILES = os.path.join(CACHE_DIR, "sec_profiles_v3.json")
COVERS = os.path.join(CACHE_DIR, "sec_covers_v3.json")
PROFILE_MAX_AGE_DAYS = 30
REPORTS = ("10-Q", "10-K", "10-KT", "10-QT", "20-F", "40-F")
# Cover-page entries that aren't common equity, or repeat shares counted elsewhere on the page.
NOT_EQUITY = re.compile(r"note|preferred|deposit[ao]ry|adr|ads|dilut|warrant|right|debenture|bond", re.I)
# Share classes with votes but no claim on the company's value, which no rule can tell from the filing's figures.
VOTES_ONLY = {1883685: ("CommonClassBMember",)}  # DraftKings
SEC_WORKERS = 4  # the rate limit in fetch.py is shared, so this only hides the network delay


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


def _load(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return {int(k): v for k, v in json.load(fh).items()}
    return {}


def _save(path, have):
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(have, fh)
    os.replace(path + ".tmp", path)


def _fill(path, have, todo, fetch):
    """Fetch each missing entry (several at a time), saving as it goes; failures are skipped until the next run."""
    def one(cik):
        try:
            return cik, fetch(cik)
        except Exception:  # noqa: BLE001 - leaves the company out today
            return cik, None

    left = todo
    for _ in range(2):  # a second try for the ones that failed
        failed = []
        with ThreadPoolExecutor(max_workers=SEC_WORKERS) as pool:
            for i, (cik, v) in enumerate(pool.map(one, left), 1):
                if v is None:
                    failed.append(cik)
                else:
                    have[cik] = v
                if i % 500 == 0:
                    _save(path, have)
        left = failed
    if todo:
        _save(path, have)
    return have


def _profile(cik):
    doc = get_json(SUBMISSIONS_URL.format(cik=cik), max_age_hours=0, sec=True, cache=False)
    r = doc.get("filings", {}).get("recent", {})
    report = None
    for form, acc, prim in zip(r.get("form", []), r.get("accessionNumber", []), r.get("primaryDocument", [])):
        if form in REPORTS:
            report = [form, acc.replace("-", ""), prim]
            break
    country = ((doc.get("addresses") or {}).get("business") or {}).get("country") or ""
    return {"sic": int(doc.get("sic") or 0), "industry": doc.get("sicDescription") or "", "country": country,
            "incorporated": doc.get("stateOfIncorporation") or "", "report": report, "fetched": dt.date.today().isoformat()}


def profiles(ciks, log=print):
    """SEC industry code, country and latest report per company, refreshed after 30 days."""
    have = _load(PROFILES)
    cutoff = (dt.date.today() - dt.timedelta(days=PROFILE_MAX_AGE_DAYS)).isoformat()
    todo = [c for c in ciks if c not in have or have[c]["fetched"] < cutoff]
    if todo:
        log(f"SEC company profiles: fetching {len(todo)}")
    return _fill(PROFILES, have, todo, _profile)


# ------------------------------------------------------------------------------------------- report cover pages

_XBRLI = "{http://www.xbrl.org/2003/instance}"
_XBRLDI = "{http://xbrl.org/2006/xbrldi}"
_CLASS_AXIS = "StatementClassOfStockAxis"
_NUMBERS = {w: i for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen "
                                       "fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(), 1)}
_NUMBERS.update({"a": 1, "an": 1, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "hundred": 100,
                 "one hundred": 100, "one-half": 0.5, "one half": 0.5, "one-third": 1 / 3, "one-quarter": 0.25,
                 "one-fourth": 0.25, "one-fifth": 0.2, "one-tenth": 0.1, "twenty-five": 25})


def is_adr(title):
    return bool(re.search(r"american depos[ia]tary|\bADSs?\b|\bADRs?\b", title or "", re.I))


def _number(t):
    """The number a phrase starts with ("eight", "two hundred (200)", "1/4", "2,400"), or None."""
    t = t.lower().strip()
    f = re.match(r"(\d+)\s*/\s*(\d+)", t)
    if f and int(f.group(2)):
        return int(f.group(1)) / int(f.group(2))
    d = re.match(r"\(?(\d[\d,]*(?:\.\d+)?)", t) or re.match(r"[a-z\s-]{3,40}\((\d[\d,]*(?:\.\d+)?)\)", t)
    if d:
        return float(d.group(1).replace(",", "")) or None
    for w in sorted(_NUMBERS, key=len, reverse=True):
        if t.startswith(w) and (len(w) > 2 or not t[len(w):len(w) + 1].isalpha()):
            n, rest = _NUMBERS[w], t[len(w):].strip()
            return n * (100 if rest.startswith("hundred") else 1000 if rest.startswith("thousand") else 1)
    return None


def adr_ratio(title):
    """Home-market shares per ADR, from a title like "American Depositary Shares, each representing eight Ordinary
    Shares" or "every three ADSs represent two Class A shares"; None if it isn't stated. Filings often run words
    together ("representingone")."""
    m = re.search(r"represent(?:s|ing|ed)?\s*(?:the right to receive|ownership of|an interest in)?\s*(.{1,60})",
                  title or "", re.I)
    shares = _number(m.group(1)) if m else None
    if not shares:
        return None
    before = title[:m.start()]
    per = re.search(r"(?:each|every)\s+(\w+)(?:\s+of which|\s+ADSs?|\s+american deposit\w+ shares?)?\s*$", before, re.I) \
        or re.search(r"(\w+)\s+(?:ADSs?|american deposit\w+ shares?)\s*$", before, re.I)
    adrs = _number(per.group(1)) if per else None
    return shares / (adrs or 1)


def parse_cover(raw):
    """{"shares": {class: count}, "symbols": {class: ticker}, "titles": [...]} from a report's XBRL document. Class
    "" is a figure given for the company as a whole."""
    root = ET.fromstring(raw)
    ctx, when = {}, {}
    for c in root.iter(_XBRLI + "context"):
        at = c.find(f"{_XBRLI}period/{_XBRLI}instant")
        when[c.get("id")] = (at.text or "").strip() if at is not None else ""
        ctx[c.get("id")] = [(m.get("dimension", "").split(":")[-1], (m.text or "").strip().split(":")[-1])
                            for m in c.iter(_XBRLDI + "explicitMember")]
    shares, symbols, titles, asof = {}, {}, [], ""
    for e in root:
        tag = e.tag.split("}")[-1]
        if tag not in ("EntityCommonStockSharesOutstanding", "TradingSymbol", "Security12bTitle") or not e.text:
            continue
        dims = ctx.get(e.get("contextRef"), [])
        if tag == "Security12bTitle":  # often also labelled with the exchange, which doesn't matter here
            titles.append(" ".join(e.text.split()))
            continue
        if any(a != _CLASS_AXIS for a, _ in dims):
            continue  # another company in a joint filing, or a split by something other than share class
        cls = dims[0][1] if dims else ""
        if tag == "TradingSymbol":
            symbols[cls] = e.text.strip()
        else:
            n = float(e.text)
            if n > 0:
                shares[cls] = n
                asof = max(asof, when.get(e.get("contextRef"), ""))
    return {"shares": shares, "symbols": symbols, "titles": titles, "asof": asof}


def share_classes(cik, shares):
    """The classes to add up: common equity only, without totals that repeat the classes beside them."""
    out = {k: n for k, n in shares.items() if k not in VOTES_ONLY.get(cik, ()) and not NOT_EQUITY.search(k)}
    if len(out) > 1:
        out.pop("", None)
    if len(out) > 2:
        big = max(out, key=out.get)
        if abs(out[big] / (sum(out.values()) - out[big]) - 1) < 0.002:
            return {big: out[big]}
    return out


def covers(ciks, prof, log=print):
    """Cover-page figures for these companies, read again only when a newer report is out."""
    have = _load(COVERS)
    todo = [c for c in ciks if prof[c]["report"] and have.get(c, {}).get("acc") != prof[c]["report"][1]]
    if todo:
        log(f"report cover pages: reading {len(todo)}")

    def fetch(cik):
        _, acc, doc = prof[cik]["report"]
        url = ARCHIVE_URL.format(cik=cik, acc=acc, doc=re.sub(r"\.html?$", "_htm.xml", doc))
        try:
            return dict(parse_cover(get_sec_bytes(url)), acc=acc)
        except NotFound:
            return {"acc": acc, "shares": {}, "symbols": {}, "titles": [], "asof": ""}

    return _fill(COVERS, have, todo, fetch)


# ------------------------------------------------------------------------------------------- share counts

def _latest_by_cik(urls):
    out = {}
    for url in urls:  # newest first
        try:
            doc = get_json(url, max_age_hours=20, sec=True)
        except NotFound:
            continue
        for d in doc.get("data", []):
            if d["cik"] not in out and d["val"] > 0:
                out[d["cik"]] = (d["val"], d["end"])
    return out


def bulk_shares():
    """({cik: (cover-page count, date)}, {cik: (income statement's average count, date)}, {cik:
    (balance-sheet count, date)}) from SEC frames."""
    today = dt.date.today()
    periods = []
    y, q = today.year, (today.month - 1) // 3 + 1
    for _ in range(4):
        periods.append(f"CY{y}Q{q}I")
        y, q = (y - 1, 4) if q == 1 else (y, q - 1)
    cover = _latest_by_cik([SHARES_URL.format(tax="dei", tag="EntityCommonStockSharesOutstanding", period=p)
                            for p in periods])
    average = _latest_by_cik([SHARES_URL.format(tax="us-gaap", tag=g, period=p[:-1]) for p in periods
                              for g in ("WeightedAverageNumberOfSharesOutstandingBasic",
                                        "WeightedAverageNumberOfDilutedSharesOutstanding")])
    balance = _latest_by_cik([SHARES_URL.format(tax="us-gaap", tag="CommonStockSharesOutstanding", period=p)
                              for p in periods])
    return cover, average, balance


def _agree(a, b):
    return bool(a and b) and 1 / 3 <= a / b <= 3


def _quote(sym):
    try:
        doc = get_json(CHART_URL.format(sym=sym), max_age_hours=6)
        meta = doc["chart"]["result"][0]["meta"]
    except Exception:  # noqa: BLE001
        return None
    price = meta.get("regularMarketPrice")
    if not price:
        return None
    splits = [(dt.datetime.fromtimestamp(e["date"], dt.timezone.utc).date().isoformat(),
               e["numerator"] / e["denominator"])
              for e in ((doc["chart"]["result"][0].get("events") or {}).get("splits") or {}).values()
              if e.get("numerator") and e.get("denominator")]
    return {"splits": splits, "price": float(price), "volume": int(meta.get("regularMarketVolume") or 0),
            "name": meta.get("longName") or meta.get("shortName") or "", "time": meta.get("regularMarketTime")}


def market_value(cik, quote, main, cover, bulk, average, balance, foreign, price_of):
    """Market value in dollars, or None if it can't be established. main = the ticker the quote is for; price_of
    gives another ticker's price (for classes with their own listing)."""
    cover = cover or {}
    adr_titles = [t for t in cover.get("titles", []) if is_adr(t)]
    ratio = 1.0
    if adr_titles:
        ratios = {adr_ratio(t) for t in adr_titles} - {None}
        if len(ratios) != 1:
            return None
        ratio = ratios.pop()
    elif foreign and not cover.get("titles"):
        return None  # can't tell whether the listing is an ADR

    def since(asof):
        """Splits after the count was taken: the price already reflects them, the count doesn't. (An ADR's split
        changes how many shares it stands for, not the home share count, but the arithmetic is the same.)"""
        f = 1.0
        for day, r in quote["splits"]:
            if asof and day > asof:
                f *= r
        return f

    classes = share_classes(cik, cover.get("shares") or {})
    if classes and balance and not average and not _agree(sum(classes.values()), balance[0]):
        return None  # the filing contradicts itself (one of the two is at the wrong scale)
    if not classes and not bulk and any(re.search(r"\bclass [a-c]\b", t, re.I) for t in cover.get("titles", [])):
        return None  # several classes, but the cover page doesn't give their counts; the average may skip some
    if len(classes) == 1 and average and 3 < average[0] / sum(classes.values()) < 50:
        classes = {}  # the cover gives one class only; the average covers them all
    if classes:
        total = 0.0
        for cls, n in classes.items():
            sym = re.sub(r"[./ ]+", "-", cover["symbols"].get(cls, "")).upper()
            p = price_of(sym) if sym and sym != main.upper() and len(classes) > 1 else None
            total += n * (p or quote["price"])
        return total * since(cover["asof"]) / ratio
    pick = bulk if bulk and (not average or _agree(bulk[0], average[0])) else average
    return quote["price"] * pick[0] * since(pick[1]) / ratio if pick else None


def load_market(log=print):
    """{cik: {ticker, name, price, mcap, sector, industry, volume, cik, country, sec_name}}, one row per company."""
    from .data import NET_INCOME, TICKERS_URL, _clean_name, is_common, merged
    tick = get_json(TICKERS_URL, max_age_hours=20, sec=True)
    listed, names = {}, {}
    for cik, name, ticker, exchange in tick["data"]:
        names.setdefault(cik, name or "")
        if exchange in ("NYSE", "Nasdaq", "CBOE") and ticker:
            if not re.search(r"-P[A-Z]?$", ticker):  # preferred stock
                listed.setdefault(cik, []).append(ticker)
    bulk, average, balance = bulk_shares()
    # Companies with a profit figure for one of the last two years: the only ones the screens can judge.
    year = dt.date.today().year
    reporting = set().union(*(merged(NET_INCOME, f"CY{y}") for y in (year - 2, year - 1, year)))
    ciks = [c for c in listed if c in reporting]
    prof = profiles(ciks, log)
    ciks = [c for c in ciks if c in prof and prof[c]["sic"] != 6221]  # 6221: gold, oil and crypto funds
    # Based or incorporated abroad (SEC's codes for foreign places contain a digit: E9 = Cayman Islands), so the
    # listing may be an ADR.
    foreign = {c for c in ciks if prof[c]["country"] not in ("", "United States")
               or (re.search(r"\d", prof[c]["incorporated"]) and prof[c]["incorporated"] != "X1")  # X1 = US
               or (prof[c]["report"] or [""])[0] in ("20-F", "40-F")}
    need = [c for c in ciks if c in foreign or c not in bulk
            or (c in average and not _agree(bulk[c][0], average[c][0]))]
    cov = covers(need, prof, log)

    def one(cik):
        for sym in listed[cik][:3]:
            q = _quote(sym)
            if q and is_common(q["name"]):
                own = {t.upper() for t in listed[cik]}
                other = lambda s: (_quote(s) or {}).get("price") if s in own else None
                mcap = market_value(cik, q, sym, cov.get(cik) if cik in needed else None, bulk.get(cik),
                                    average.get(cik), balance.get(cik), cik in foreign, other)
                return cik, sym, q, mcap
        return cik, None, None, None

    needed = set(need)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=6) as pool:
        quotes = list(pool.map(one, ciks))
    priced = sum(1 for _, _, q, _ in quotes if q)
    if priced < 0.5 * len(ciks):
        raise RuntimeError(f"Yahoo gave prices for only {priced} of {len(ciks)} companies")
    out = {}
    for cik, sym, q, mcap in quotes:
        if not q or not mcap:
            continue
        sector, industry = _sector(prof[cik]["sic"])
        out[cik] = {"ticker": sym, "name": _clean_name(q["name"] or names[cik]), "price": q["price"], "mcap": mcap,
                    "sector": sector, "industry": industry or prof[cik]["industry"].title(), "volume": q["volume"],
                    "cik": cik, "country": prof[cik]["country"] or "United States", "sec_name": names[cik]}
    log(f"market data: {len(out)} companies ({priced - len(out)} left out: share count or ADR ratio unclear) "
        f"in {time.time() - t0:.0f}s")
    return out
