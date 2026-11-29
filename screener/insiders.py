"""Insider buying and selling from SEC's Form 4 filings (the quarterly "Insider Transactions Data Sets").

Lynch: "Insiders might sell their shares for any number of reasons, but they buy them for only one: they think the
price will rise." So the signal here is open-market purchases (Form 4 code P) by officers and directors, counted by
the number of different insiders buying: several buying at once ("cluster buying") says more than one. Sales (code S)
are shown but not scored, and sales under pre-arranged 10b5-1 plans are left out entirely. Grants, option exercises
and shares withheld for tax aren't trades and are ignored. Large holders who aren't officers or directors (funds
over 10%) are left out too.

SEC publishes each quarter's file a few weeks after the quarter ends, so the live view lags by up to about four
months at its oldest edge; the window is the last four published quarters.
"""
import csv
import datetime as dt
import io
import json
import os
import zipfile

from .fetch import CACHE_DIR, NotFound, get_bytes

BASES = ("https://www.sec.gov/files/datastandardsinnovation/data/insider-transactions-data-sets/{q}_form345.zip",
         "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{q}_form345.zip")


def _quarter_end(y, q):
    return dt.date(y, 12, 31) if q == 4 else dt.date(y, 3 * q + 1, 1) - dt.timedelta(days=1)


def _rows(z, name):
    with z.open(name) as fh:
        yield from csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8", errors="replace"), delimiter="\t",
                                  quoting=csv.QUOTE_NONE)


def summarize(y, q, log=print):
    """{issuer CIK: {"buy": $, "sell": $, "buyers": [owner CIKs]}} for one quarter, or None if not published."""
    path = os.path.join(CACHE_DIR, f"insiders-{y}q{q}.json")
    recent = (dt.date.today() - _quarter_end(y, q)).days < 200
    if os.path.exists(path) and not recent:
        with open(path, encoding="utf-8") as fh:
            return {int(k): v for k, v in json.load(fh).items()}
    raw = None
    for base in BASES:
        try:
            raw = get_bytes(base.format(q=f"{y}q{q}"), max_age_hours=20 if recent else 24 * 365, sec=True)
            break
        except NotFound:
            continue
    if raw is None:
        return None
    z = zipfile.ZipFile(io.BytesIO(raw))
    issuer, plan = {}, set()
    for s in _rows(z, "SUBMISSION.tsv"):
        if s["DOCUMENT_TYPE"] in ("4", "4/A"):
            issuer[s["ACCESSION_NUMBER"]] = int(s["ISSUERCIK"])
            if s.get("AFF10B5ONE") in ("1", "true", "True"):
                plan.add(s["ACCESSION_NUMBER"])
    owner = {}
    for o in _rows(z, "REPORTINGOWNER.tsv"):
        rel = o["RPTOWNER_RELATIONSHIP"] or ""
        if ("Director" in rel or "Officer" in rel) and o["ACCESSION_NUMBER"] not in owner:
            owner[o["ACCESSION_NUMBER"]] = o["RPTOWNERCIK"]
    out = {}
    for t in _rows(z, "NONDERIV_TRANS.tsv"):
        acc, code = t["ACCESSION_NUMBER"], t["TRANS_CODE"]
        if code not in ("P", "S") or acc not in issuer or acc not in owner:
            continue
        if code == "S" and acc in plan:
            continue
        try:
            value = float(t["TRANS_SHARES"]) * float(t["TRANS_PRICEPERSHARE"])
        except ValueError:
            continue
        if value <= 0:
            continue
        rec = out.setdefault(issuer[acc], {"buy": 0.0, "sell": 0.0, "buyers": []})
        if code == "P":
            rec["buy"] += value
            if owner[acc] not in rec["buyers"]:
                rec["buyers"].append(owner[acc])
        else:
            rec["sell"] += value
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh)
    log(f"insider trades {y}Q{q}: {len(out)} companies")
    return out


def window(as_of=None, log=print):
    """Combined last four quarters ending on or before as_of (default: the latest four SEC has published)."""
    as_of = as_of or dt.date.today()
    y, q = as_of.year, (as_of.month - 1) // 3 + 1
    if _quarter_end(y, q) > as_of:
        y, q = (y - 1, 4) if q == 1 else (y, q - 1)
    got, tries, quarters = {}, 0, []
    while len(quarters) < 4 and tries < 7:
        s = summarize(y, q, log)
        if s is not None:
            quarters.append(f"{y}Q{q}")
            for cik, v in s.items():
                rec = got.setdefault(cik, {"buy": 0.0, "sell": 0.0, "buyers": set()})
                rec["buy"] += v["buy"]
                rec["sell"] += v["sell"]
                rec["buyers"].update(v["buyers"])
        elif quarters:
            break  # a gap after published quarters: stop rather than reach further back
        y, q = (y - 1, 4) if q == 1 else (y, q - 1)
        tries += 1
    return got, list(reversed(quarters))


def add(allres, as_of=None, log=print):
    """Attach insider figures to every company; returns the quarters used."""
    try:
        data, quarters = window(as_of, log)
    except Exception as e:  # noqa: BLE001 - the screens still run without insider data
        log(f"insider data unavailable ({e})")
        data, quarters = {}, []
    for r in allres:
        v = data.get(r["cik"])
        r["ins_buy"] = v["buy"] if v else 0.0
        r["ins_sell"] = v["sell"] if v else 0.0
        r["ins_buyers"] = len(v["buyers"]) if v else 0
        r["ins_known"] = bool(quarters)
    return quarters


def label(r):
    """Short text for a table cell, e.g. "3 bought $1.2M"."""
    if not r.get("ins_known"):
        return ""
    if r["ins_buyers"]:
        return f"{r['ins_buyers']} bought ${_m(r['ins_buy'])}"
    return f"sold ${_m(r['ins_sell'])}" if r["ins_sell"] else ""


def _m(x):
    return f"{x / 1e9:.1f}B" if x >= 1e9 else f"{x / 1e6:.1f}M" if x >= 1e6 else f"{x / 1e3:.0f}K"
