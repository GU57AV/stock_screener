"""Bank call-report data from the FDIC (the public BankFind API, api.fdic.gov), for every FDIC-insured bank.

Used two ways:
- Commercial real estate concentration for listed banks: construction + multifamily + non-owner-occupied commercial
  property loans as a share of capital. Regulators' 2006 guidance gives a bank closer scrutiny above 300% (and above
  100% for construction alone): a bank that lends mostly against one kind of property can lose its equity in one bad
  market even while its loans look clean.
- Stress alerts: quarter-on-quarter jumps in bad loans, the Texas ratio, write-offs, losses, capital or deposits, for
  listed and private banks alike. Bad-loan ratios lag; a sudden jump is the warning.

Call reports are due 30 days after each quarter (35 for large banks), so the latest quarter is usually available
about five weeks after it ends.
"""
import datetime as dt
import re
from urllib.parse import quote

from .fetch import NotFound, get_json

INST_URL = ("https://api.fdic.gov/banks/institutions?filters=ACTIVE:1"
            "&fields=NAME,CERT,NAMEHCR,RSSDHCR,STALP,CITY&limit=10000")
FIN_FIELDS = ("CERT,REPDTE,ASSET,EQ,INTAN,LNATRES,LNLSNET,LNRECONS,LNREMULT,LNRENROT,NCLNLS,ORE,NETINC,NTLNLSR,"
              "DEP,ROA")
FIN_URL = "https://api.fdic.gov/banks/financials?filters=REPDTE:{d}&fields=" + FIN_FIELDS + "&limit=10000"
DOLLARS = ("ASSET", "EQ", "INTAN", "LNATRES", "LNLSNET", "LNRECONS", "LNREMULT", "LNRENROT", "NCLNLS", "ORE",
           "NETINC", "DEP")
ALERT_MIN_ASSETS = 0  # every insured bank, however small

# The FDIC abbreviates holding company names; bring both sides to the same short forms.
CANON = {"BANCORP": "BCORP", "BANCORPORATION": "BCORP", "FINANCIAL": "FINL", "BANCSHARES": "BCSHS",
         "BANKSHARES": "BKSHS", "SERVICES": "SVCS", "SERVICE": "SVC", "NATIONAL": "NATL", "COMMUNITY": "CMNTY",
         "GROUP": "GRP", "CAPITAL": "CAP", "CORPORATION": "", "CORP": "", "INC": "", "INCORPORATED": "",
         "COMPANY": "", "CO": "", "THE": "", "LTD": "", "HOLDINGS": "", "HOLDING": "", "HLDGS": "", "HLDG": "",
         "PLC": "", "NA": "", "N": "", "A": "", "AND": "", "OF": ""}
STATE_SUFFIX = re.compile(r"[/\\]([A-Z]{2})[/\\]?\s*$")


def _norm(s):
    s = STATE_SUFFIX.sub("", (s or "").upper())
    s = re.sub(r"[^A-Z0-9 ]", " ", s.replace("&", " AND "))
    return " ".join(CANON.get(w, w) for w in s.split() if CANON.get(w, w))


def _state(s):
    m = STATE_SUFFIX.search((s or "").upper())
    return m.group(1) if m else None


def institutions():
    doc = get_json(INST_URL, max_age_hours=20)
    return [x["data"] for x in doc["data"]]


def quarter(d):
    """{CERT: figures} for one report date (a quarter end), or None if the FDIC doesn't have it yet. Dollar
    figures in dollars (the API gives thousands)."""
    old = (dt.date.today() - d).days > 200
    try:
        doc = get_json(FIN_URL.format(d=d.strftime("%Y%m%d")), max_age_hours=24 * 30 if old else 20)
    except NotFound:
        return None
    if not doc.get("data"):
        return None
    out = {}
    for x in doc["data"]:
        r = x["data"]
        out[r["CERT"]] = {k: (r.get(k) or 0) * (1000 if k in DOLLARS else 1) for k in r}
    return out


def _quarter_ends(as_of, n):
    """The n most recent quarter ends whose call reports were due by as_of (45 days after quarter end)."""
    live = as_of >= dt.date.today()
    y, q = as_of.year, (as_of.month - 1) // 3  # q = quarters already ended this year
    out = []
    while len(out) < n:
        if q == 0:
            y, q = y - 1, 4
        d = dt.date(y, 12, 31) if q == 4 else dt.date(y, 3 * q + 1, 1) - dt.timedelta(days=1)
        if live or (as_of - d).days >= 45:  # live: just try; backtest: only reports that were due
            out.append(d)
        q -= 1
    return out


def load(as_of=None, log=print):
    """(latest quarter, previous quarter, the quarter a year before, institutions). Each quarter is
    {CERT: figures}; any can be {} if unavailable."""
    as_of = as_of or dt.date.today()
    got = []
    for d in _quarter_ends(as_of, 6):
        q = quarter(d)
        if q:
            got.append((d, q))
        if len(got) == 5:
            break
    if not got:
        return None
    log(f"FDIC call reports: latest {got[0][0]}, {len(got[0][1])} banks")
    return got, institutions()


def metrics(f):
    """Ratios from one bank's (or one holding company's summed) figures."""
    capital = f["EQ"] + f["LNATRES"]
    tce = f["EQ"] - f["INTAN"]
    npa = f["NCLNLS"] + f["ORE"]
    cre = f["LNRECONS"] + f["LNREMULT"] + f["LNRENROT"]
    return {
        "assets": f["ASSET"],
        "npa_ratio": npa / f["ASSET"] if f["ASSET"] else None,
        "texas": npa / (tce + f["LNATRES"]) if tce + f["LNATRES"] > 0 else None,
        "cre_conc": cre / capital if capital > 0 else None,
        "cons_conc": f["LNRECONS"] / capital if capital > 0 else None,
        "tce_ratio": tce / (f["ASSET"] - f["INTAN"]) if f["ASSET"] > f["INTAN"] else None,
        "nco": f.get("NTLNLSR"),
        "roa": f.get("ROA"),
        "deposits": f["DEP"],
        "multifamily_share": f["LNREMULT"] / f["LNLSNET"] if f["LNLSNET"] else None,
    }


def _sum(rows):
    out = {k: 0.0 for k in DOLLARS}
    for r in rows:
        for k in DOLLARS:
            out[k] += r.get(k, 0)
    # Rates can't be summed: weight by assets.
    a = out["ASSET"] or 1
    out["NTLNLSR"] = sum(r.get("NTLNLSR", 0) * r["ASSET"] for r in rows) / a
    out["ROA"] = sum(r.get("ROA", 0) * r["ASSET"] for r in rows) / a
    return out


def alerts(now, prev, year_ago=None):
    """Signs of sudden stress between two quarters, as short phrases. Each is tuned so that ordinary banking doesn't
    trip it: card lenders write off 3-5% of loans every year, and capital ratios dip when a bank pays its parent a
    dividend, so write-offs count only when they double, and a capital fall only when the bank is losing money."""
    out = []
    if prev is None:
        return out
    if now["npa_ratio"] is not None and prev["npa_ratio"] is not None:
        jump = now["npa_ratio"] - prev["npa_ratio"]
        if jump >= 0.01 or (now["npa_ratio"] >= 0.01 and now["npa_ratio"] >= 3 * max(prev["npa_ratio"], 0.001)):
            out.append(f"bad loans {prev['npa_ratio']:.1%} to {now['npa_ratio']:.1%} of assets")
    if now["texas"] is not None and prev["texas"] is not None:
        if (now["texas"] >= 0.5 > prev["texas"]) or now["texas"] - prev["texas"] >= 0.25:
            out.append(f"Texas ratio {prev['texas']:.0%} to {now['texas']:.0%}")
    if now["nco"] is not None and now["nco"] >= 2.0 and now["nco"] >= 2 * max(prev["nco"] or 0, 0.25):
        out.append(f"write-offs {prev['nco'] or 0:.1f}% to {now['nco']:.1f}% of loans (annualised)")
    if now["roa"] is not None and now["roa"] <= -1.0:
        out.append(f"losing {-now['roa']:.1f}% of assets a year")
    if now["tce_ratio"] is not None and prev["tce_ratio"] is not None and (now["roa"] or 0) < 0:
        if prev["tce_ratio"] - now["tce_ratio"] >= 0.02 or (now["tce_ratio"] < 0.05 <= prev["tce_ratio"]):
            out.append(f"tangible capital {prev['tce_ratio']:.1%} to {now['tce_ratio']:.1%}")
    if prev["deposits"] and now["deposits"] < 0.85 * prev["deposits"]:
        out.append(f"deposits down {1 - now['deposits'] / prev['deposits']:.0%} in a quarter")
    return out


def serious(now, a):
    """Worth an alert: two or more signals, or one severe one. Not when the only trouble is losses at a bank with
    15%+ tangible capital: that is nearly always a newly opened bank losing money by plan, with plenty of cushion."""
    credit = any(x.startswith(("bad loans", "Texas ratio", "write-offs", "deposits")) for x in a)
    if not credit and (now["tce_ratio"] or 0) >= 0.15:
        return False
    if len(a) >= 2:
        return True
    return bool(a) and ((now["texas"] or 0) >= 1.0 or (now["roa"] or 0) <= -2.0
                        or any(x.startswith("bad loans") for x in a) and (now["npa_ratio"] or 0) >= 0.03)


def closed_banks(certs, log=print):
    """{CERT: name, place, closing date and what happened} for banks no longer on the FDIC's active list. Most have
    simply merged; only those in the FDIC's failure records are called failures."""
    if not certs:
        return {}
    ids = "CERT:(" + " OR ".join(str(c) for c in certs) + ")"

    def fetch(endpoint, filters, fields):
        url = f"https://api.fdic.gov/banks/{endpoint}?filters={quote(filters)}&fields={fields}&limit=1000"
        return [x["data"] for x in get_json(url, max_age_hours=20).get("data", [])]

    try:
        inst = fetch("institutions", ids, "CERT,NAME,CITY,STALP,NAMEHCR,ENDEFYMD")
        failed = {r["CERT"]: r for r in fetch("failures", ids, "CERT,FAILDATE,RESTYPE,BIDNAME")
                  if r.get("RESTYPE") == "FAILURE"}
        merged = {r["CERT"]: r for r in fetch("history", ids + " AND CHANGECODE:223", "CERT,EFFDATE,ACQ_INSTNAME")}
    except Exception as e:  # noqa: BLE001 - the banks still leave the alerts, just without details
        log(f"FDIC closing details unavailable ({e})")
        return {}
    out = {}
    for b in inst:
        c = b["CERT"]
        if c in failed:
            what = "**Failed**, taken over by the FDIC"
            if failed[c].get("BIDNAME"):
                what += f"; acquired by {failed[c]['BIDNAME'].title()}"
        elif c in merged:
            what = f"Merged into {merged[c].get('ACQ_INSTNAME') or 'another bank'} (no FDIC assistance)"
        else:
            what = "No longer active; no failure or merger on record"
        out[c] = {"name": b["NAME"], "city": b.get("CITY") or "", "state": b.get("STALP") or "",
                  "holder": b.get("NAMEHCR") or "", "closed": b.get("ENDEFYMD") or "", "what": what,
                  "failed": c in failed}
    return out


def analyze(allres, as_of=None, log=print):
    """Attach FDIC figures to listed banks, and return stress alerts for every FDIC-insured bank."""
    for r in allres:
        r.setdefault("cre_conc", None)
        r.setdefault("cons_conc", None)
        r.setdefault("fdic_alerts", [])
    try:
        loaded = load(as_of, log)
    except Exception as e:  # noqa: BLE001 - the screens run without it
        log(f"FDIC data unavailable ({e})")
        return {"date": None, "banks": []}
    if not loaded:
        return {"date": None, "banks": []}
    quarters, inst = loaded
    (d0, q0) = quarters[0]
    q1 = quarters[1][1] if len(quarters) > 1 else {}
    q4 = quarters[4][1] if len(quarters) > 4 else {}

    # Holding companies: banks grouped by their top holder (or alone).
    group = {}
    names = {}
    for b in inst:
        hc = b.get("RSSDHCR") or f"cert{b['CERT']}"
        group.setdefault(hc, []).append(b["CERT"])
        names.setdefault(hc, b.get("NAMEHCR") or b["NAME"])
    index = {}
    for b in inst:
        hc = b.get("RSSDHCR") or f"cert{b['CERT']}"
        for k in {_norm(b.get("NAMEHCR")), _norm(b["NAME"])}:
            if k:
                index.setdefault(k, set()).add((hc, b["STALP"]))

    def group_metrics(hc, q):
        rows = [q[c] for c in group[hc] if c in q]
        return metrics(_sum(rows)) if rows else None

    matched = 0
    for r in allres:
        if not r.get("bank"):
            continue
        name = r.get("sec_name") or r["name"]
        cands = index.get(_norm(name), set())
        st = _state(name)
        hcs = {h for h, s in cands if not st or s == st} or {h for h, s in cands}
        if len(hcs) != 1:
            continue
        hc = hcs.pop()
        now = group_metrics(hc, q0)
        if not now:
            continue
        matched += 1
        r["fdic_name"] = names[hc]
        r["cre_conc"], r["cons_conc"] = now["cre_conc"], now["cons_conc"]
        r["multifamily_share"] = now["multifamily_share"]
        a = alerts(now, group_metrics(hc, q1))
        r["fdic_alerts"] = a if serious(now, a) else []
        r["fdic_watch"] = a
    log(f"FDIC: matched {matched} of {sum(1 for r in allres if r.get('bank'))} listed banks")

    # Every insured bank, listed or not: alerts on the bank itself.
    banks = []
    info = {b["CERT"]: b for b in inst}
    for cert, f in q0.items():
        if f["ASSET"] < ALERT_MIN_ASSETS:
            continue
        now = metrics(f)
        prev = metrics(q1[cert]) if cert in q1 else None
        a = alerts(now, prev)
        if serious(now, a):
            b = info.get(cert, {})
            banks.append(dict(now, cert=cert, name=b.get("NAME", f"FDIC #{cert}"), city=b.get("CITY", ""),
                              state=b.get("STALP", ""), holder=b.get("NAMEHCR") or "", alerts=a))
    banks.sort(key=lambda b: (-len(b["alerts"]), -b["assets"]))
    # Banks that have closed since the call report aren't alerts any more: list them apart, saying what happened.
    gone = [b for b in banks if b["cert"] not in info]
    details = closed_banks([b["cert"] for b in gone], log) if as_of is None else {}
    for b in gone:
        b.update(details.get(b["cert"], {"closed": "", "what": "No longer active", "failed": False}))
    gone.sort(key=lambda b: (not b["failed"], -b["assets"]))
    return {"date": d0, "banks": [b for b in banks if b["cert"] in info], "closed": gone}
