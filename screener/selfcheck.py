"""Grade the screens: python -m screener.selfcheck [--dir .]

Two kinds of evidence, written to SELFCHECK.md:

1. Backtest. Rerun every screen as of past dates (every six months since mid-2021), using only filings that were due
   by then, and measure each pick list's total return over the next 12 months against the average stock screened
   that day. Also checks whether each score sorts stocks the right way (higher score, higher return), which is what
   tells you which weights to change.
2. Live record. Each daily run saves a snapshot of the pick lists once a week (history/); this compares every snapshot
   with today's market values. No hindsight possible, but it takes months to mean anything.

Biases to keep in mind, all of which flatter the backtest:
- Survivorship: only companies listed today are in it. Ones that went bust or were taken over since are missing,
  which matters most for net-nets and turnarounds.
- Market values on past dates are today's value scaled by the price change, ignoring share issuance and buybacks.
- SEC frames hold the latest filed figure for each period, so later restatements can leak in.
"""
import argparse
import csv
import datetime as dt
import glob
import gzip
import io
import os
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor

from . import data, pages
from .fetch import NotFound, get_json
from .screen import MIN_MCAP

CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=10y&interval=1mo&events=div,split"
HORIZON_MONTHS = 12
SNAPSHOT_EVERY_DAYS = 6


# ---------------------------------------------------------------------------------------------- prices

def monthly(ticker):
    """{'YYYY-MM': (close, adjusted close)} at each month end. Close is split-adjusted; the adjusted close also
    adds back dividends (total return). {} if Yahoo has nothing."""
    sym = ticker.replace("/", "-").replace(".", "-")
    try:
        doc = get_json(CHART_URL.format(sym=sym), max_age_hours=24 * 7)
    except NotFound:
        return {}
    except Exception:  # noqa: BLE001 - a missing price history just leaves the company out
        return {}
    try:
        res = doc["chart"]["result"][0]
        ts = res["timestamp"]
        close = res["indicators"]["quote"][0]["close"]
        adj = res["indicators"]["adjclose"][0]["adjclose"]
    except (KeyError, IndexError, TypeError):
        return {}
    out = {}
    for t, c, a in zip(ts, close, adj):
        if c and a:
            out[dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m")] = (c, a)
    return out


def load_prices(market, log):
    tickers = [c["ticker"] for c in market.values() if c["mcap"] >= 10e6]
    log(f"price history for {len(tickers)} tickers (cached a week)")
    with ThreadPoolExecutor(max_workers=6) as pool:
        hist = dict(zip(tickers, pool.map(monthly, tickers)))
    got = sum(1 for h in hist.values() if h)
    log(f"  {got} with prices")
    return hist if got > len(tickers) * 0.5 else None


def _month(d, plus=0):
    y, m = d.year, d.month + plus
    y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
    return f"{y:04d}-{m:02d}"


# ---------------------------------------------------------------------------------------------- backtest

def backtest_dates(today=None):
    today = today or dt.date.today()
    out, d = [], dt.date(2021, 6, 30)
    while _month(d, HORIZON_MONTHS) < _month(today):
        out.append(d)
        d = dt.date(d.year, 12, 31) if d.month == 6 else dt.date(d.year + 1, 6, 30)
    return out


def market_as_of(market, hist, d):
    """Today's market table scaled back to month end d by each stock's split-adjusted price."""
    now_key, key = max(max(h) for h in hist.values() if h), _month(d)
    out = {}
    for cik, c in market.items():
        h = hist.get(c["ticker"])
        if not h or key not in h:
            continue
        last = h.get(now_key) or h[max(h)]
        ratio = h[key][0] / last[0]
        out[cik] = dict(c, mcap=c["mcap"] * ratio, price=h[key][0])
    return out


def forward(hist, ticker, d):
    h = hist.get(ticker) or {}
    a, b = h.get(_month(d)), h.get(_month(d, HORIZON_MONTHS))
    return b[1] / a[1] - 1 if a and b else None


def run_backtest(market, hist, log):
    from .__main__ import compute  # avoid a circular import at load time
    periods = []
    for d in backtest_dates():
        f = data.load_fundamentals(lambda m: None, as_of=d)
        # Guard against hindsight: nothing in the data may end after the as-of date.
        latest_end = max((v["end"] for fr in f["ni_annual"].values() for v in fr.values()), default=d)
        assert latest_end <= d, f"backtest {d} sees a fiscal year ending {latest_end}"
        treasury = data.treasury_10y(log, as_of=d)
        mkt = market_as_of(market, hist, d)
        allres, results, cutoff, _ = compute(mkt, f, treasury, as_of=d)
        for r in allres:
            r["fwd"] = forward(hist, r["ticker"], d)
        allres = [r for r in allres if r["fwd"] is not None]
        results = [r for r in allres if r["mcap"] >= MIN_MCAP]
        bench = statistics.mean(r["fwd"] for r in results)
        bench_small = statistics.mean(r["fwd"] for r in allres)
        bank_rows = [r for r in allres if r.get("bank") and r["mcap"] >= 100e6]
        bench_bank = statistics.mean(r["fwd"] for r in bank_rows) if bank_rows else bench
        per = {"date": d, "bench": bench, "bench_small": bench_small, "n": len(results), "screens": {},
               "rows": results, "all": allres}
        for short, _, _, test in pages.screens(cutoff):
            picks = [r for r in allres if test(r)]
            base = bench_small if short == "Net-net" else bench_bank if short == "Bank" else bench
            per["screens"][short] = {
                "n": len(picks),
                "ret": statistics.mean(r["fwd"] for r in picks) if picks else None,
                "base": base,
                "hit": sum(r["fwd"] > base for r in picks) / len(picks) if picks else None,
            }
        log(f"backtest {d}: {len(results)} companies, average 12-month return {bench:+.1%}; "
            + ", ".join(f"{k} {v['n']}" for k, v in per["screens"].items()))
        periods.append(per)
    return periods


def buckets(periods, key, edges, labels, eligible=lambda r: True):
    """Average excess return (vs that date's average stock) by bucket of a score, pooled over all dates."""
    out = {lab: [] for lab in labels}
    for p in periods:
        for r in p["rows"]:
            v = r.get(key)
            if v is None or not eligible(r):
                continue
            for lo, hi, lab in zip(edges, edges[1:], labels):
                if lo <= v < hi:
                    out[lab].append(r["fwd"] - p["bench"])
                    break
    return [(lab, len(xs), statistics.mean(xs) if xs else None, statistics.median(xs) if xs else None)
            for lab, xs in out.items()]


# ---------------------------------------------------------------------------------------------- live record

def snapshot(allres, cutoff, out_dir, log):
    """Save today's pick lists (and every company's market value, for the benchmark) about once a week."""
    hist_dir = os.path.join(out_dir, "history")
    os.makedirs(hist_dir, exist_ok=True)
    today = dt.date.today()
    existing = sorted(glob.glob(os.path.join(hist_dir, "*.csv.gz")))
    if existing:
        last = dt.date.fromisoformat(os.path.basename(existing[-1])[:10])
        if (today - last).days < SNAPSHOT_EVERY_DAYS:
            return
    scr = pages.screens(cutoff)
    path = os.path.join(hist_dir, f"{today.isoformat()}.csv.gz")
    with gzip.open(path, "wt", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["cik", "ticker", "mcap", "passes"])
        for r in allres:
            w.writerow([r["cik"], r["ticker"], round(r["mcap"]), ";".join(s for s, _, _, t in scr if t(r))])
    log(f"saved snapshot {path}")


def live_record(market, out_dir):
    """Each snapshot at least a month old: average change in market value of each pick list against all companies."""
    rows = []
    now = {c["cik"]: c["mcap"] for c in market.values()}
    for path in sorted(glob.glob(os.path.join(out_dir, "history", "*.csv.gz"))):
        d = dt.date.fromisoformat(os.path.basename(path)[:10])
        if (dt.date.today() - d).days < 28:
            continue
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            snap = list(csv.DictReader(fh))
        chg = {}
        for s in snap:
            cik, m0 = int(s["cik"]), float(s["mcap"])
            if cik in now and m0 > 0:
                chg[cik] = (now[cik] / m0 - 1, s["passes"].split(";") if s["passes"] else [], m0)
        big = [v[0] for v in chg.values() if v[2] >= MIN_MCAP]
        if not big:
            continue
        row = {"date": d, "bench": statistics.mean(big), "missing": len(snap) - len(chg)}
        for short in ("Lynch", "Buffett", "Magic", "Piotroski", "Net-net", "Bank"):
            xs = [v[0] for v in chg.values() if short in v[1]]
            row[short] = (statistics.mean(xs), len(xs)) if xs else None
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------------------------- page

def pct(x, sign=True):
    return "" if x is None else (f"{x * 100:+.1f}%" if sign else f"{x * 100:.0f}%")


def page(periods, live, coverage):
    names = ["Lynch", "Buffett", "Magic", "Piotroski", "Net-net", "Bank"]
    out = ["# Self-check: how the screens have done", "",
           f"Updated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC. Back to the [overview](README.md). "
           "Past results, measured with known biases (below), say little about the future; use this to find which "
           "rules help and which don't, not to predict returns.", ""]

    if periods:
        out += ["## Backtest", "",
                f"Every screen rerun as of each date below with only the filings due by then, then held {HORIZON_MONTHS} "
                "months (total return, dividends included). **Excess** = the pick list's average return minus the "
                "average stock screened that day (equal weight, over $250M; over $20M for net-nets; the average bank "
                "over $100M for banks). **Beat** = share "
                "of picks that did better than that average.", ""]
        out.append("| Screen | Dates | Avg picks | Avg return | Avg excess | Dates ahead | Beat |")
        out.append("|---|---|---|---|---|---|---|")
        for s in names:
            ps = [p["screens"][s] for p in periods if p["screens"][s]["ret"] is not None]
            if not ps:
                out.append(f"| {s} | 0 | | | | | |")
                continue
            ex = [p["ret"] - p["base"] for p in ps]
            out.append(f"| {s} | {len(ps)} | {statistics.mean(p['n'] for p in ps):.0f} | "
                       f"{pct(statistics.mean(p['ret'] for p in ps))} | **{pct(statistics.mean(ex))}** | "
                       f"{sum(e > 0 for e in ex)} of {len(ex)} | {pct(statistics.mean(p['hit'] for p in ps), False)} |")
        out += ["", "By date (pick list's return / average stock's return):", ""]
        out.append("| As of | Average stock | " + " | ".join(names) + " |")
        out.append("|---|---|" + "---|" * len(names))
        for p in periods:
            cells = []
            for s in names:
                v = p["screens"][s]
                cells.append(f"{pct(v['ret'])} ({v['n']})" if v["ret"] is not None else "")
            out.append(f"| {p['date']} | {pct(p['bench'])} | " + " | ".join(cells) + " |")

        out += ["", "## Do the scores sort stocks the right way?", "",
                "Average and median excess return by score, all dates pooled. A score that works rises from the "
                "top row to the bottom; one that's flat or backwards is a candidate for new weights.", ""]
        tests = [
            ("Lynch score (profitable companies)", "score", [1, 20, 40, 60, 80, 101],
             ["1–19", "20–39", "40–59", "60–79", "80–100"], lambda r: r["pe"]),
            ("Buffett-Munger score (profitable companies)", "bm_score", [1, 20, 40, 60, 80, 101],
             ["1–19", "20–39", "40–59", "60–79", "80–100"], lambda r: r["pe"]),
            ("Piotroski F-score", "f_score", [0, 4, 6, 8, 10], ["0–3", "4–5", "6–7", "8–9"], lambda r: True),
            ("Magic Formula rank (lower is better)", "mf_rank", [1, 31, 101, 301, 1001, 99999],
             ["1–30", "31–100", "101–300", "301–1000", "1001+"], lambda r: True),
            ("PEG (Lynch)", "peg", [0, 0.5, 1, 1.5, 2.5, 999], ["under 0.5", "0.5–1", "1–1.5", "1.5–2.5", "2.5+"],
             lambda r: True),
            ("Officers and directors buying on the open market, last 12 months", "ins_buyers", [0, 1, 2, 3, 999],
             ["none", "1 insider", "2 insiders", "3 or more"], lambda r: True),
            ("Altman Z (non-financials)", "z", [-999, 1.81, 2.99, 999], ["distress (<1.81)", "grey", "safe (>2.99)"],
             lambda r: True),
        ]
        for title, key, edges, labels, elig in tests:
            out += [f"**{title}**", "", "| Bucket | Stock-dates | Avg excess | Median excess |", "|---|---|---|---|"]
            for lab, n, mean, med in buckets(periods, key, edges, labels, elig):
                out.append(f"| {lab} | {n} | {pct(mean)} | {pct(med)} |")
            out.append("")

    out += ["## Live record", ""]
    if live:
        out += ["Change in market value since each weekly snapshot (price only, no dividends), pick list vs. all "
                "companies over $250M. Companies that have since delisted are left out (count in the last column).", "",
                "| Snapshot | All companies | " + " | ".join(names) + " | Gone |",
                "|---|---|" + "---|" * len(names) + "---|"]
        for r in live:
            cells = [f"{pct(r[s][0])} ({r[s][1]})" if r[s] else "" for s in names]
            out.append(f"| {r['date']} | {pct(r['bench'])} | " + " | ".join(cells) + f" | {r['missing']} |")
    else:
        out.append("Snapshots start with the first daily run; the first comparison appears after four weeks.")

    out += ["", "## Data coverage", "",
            "Share of companies over $250M with each figure today. Low coverage means a screen silently skips "
            "companies; it's the first place to look when improving the data.", "",
            "| Figure | Coverage |", "|---|---|"]
    out += [f"| {k} | {v:.0%} |" for k, v in coverage]
    out += ["", BIASES]
    return "\n".join(out) + "\n"


BIASES = """## Known biases

- **Survivorship.** Only companies listed today are in the backtest. Ones that went bust or were bought since are
  missing, which flatters net-nets and turnarounds most, and all screens somewhat.
- **Past market values** are today's scaled by the price change, ignoring shares issued or bought back since.
- **Restatements.** SEC frames keep the latest filed figure for each period, so later corrections can leak in. Filing
  dates are approximated by the deadlines (75 days after a fiscal year, 50 after a quarter).
- **Small sample.** A handful of six-month steps over one market cycle. Differences of a few percent are noise.
"""


def coverage(results):
    fields = [("P/E (positive earnings)", "pe"), ("Earnings growth", "growth"), ("Debt reported", "debt"),
              ("5-year ROE", "roe_avg"), ("Owner earnings", "owner_earnings"), ("Gross margin", "gross_margin"),
              ("Inventory growth", "inventory_growth"), ("Piotroski F-score", "f_score"), ("Altman Z", "z"),
              ("Magic Formula inputs", "mf_ey")]
    return [(name, sum(r.get(k) is not None for r in results) / len(results)) for name, k in fields]


def main(argv=None):
    p = argparse.ArgumentParser(prog="screener.selfcheck", description=__doc__.splitlines()[0])
    p.add_argument("--dir", default=".")
    p.add_argument("--no-backtest", action="store_true", help="live record and coverage only")
    args = p.parse_args(argv)
    log = lambda msg: print(msg, file=sys.stderr)
    from .__main__ import compute

    market = data.load_market(log)
    f = data.load_fundamentals(log)
    treasury = data.treasury_10y(log)
    _, results, _, _ = compute(market, f, treasury)
    periods = []
    if not args.no_backtest:
        hist = load_prices(market, log)
        if hist:
            periods = run_backtest(market, hist, log)
        else:
            log("price history unavailable; skipping the backtest")
    text = page(periods, live_record(market, args.dir), coverage(results))
    with open(os.path.join(args.dir, "SELFCHECK.md"), "w", encoding="utf-8") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()
