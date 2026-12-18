"""python -m screener [--dir .] [--csv screen.csv] [--ticker AAPL ...]

Writes README.md (overview), LYNCH.md, BUFFETT.md, MAGIC.md, PIOTROSKI.md, GRAHAM.md and BANKS.md into --dir.
"""
import argparse
import os
import sys

from . import bank_page, banks, buffett, data, fdic, graham, insiders, pages, quant, quant_pages, report, screen, selfcheck


def compute(market, f, treasury, as_of=None, log=lambda m: None):
    """Run every screen. Returns (all companies down to $20M, those over $250M, Piotroski's book/price cutoff,
    FDIC stress alerts for every insured bank)."""
    # Everything down to $20M for the net-nets; the other screens use companies over $250M.
    allres = screen.run(market, f, min_mcap=quant.NETNET_MIN_MCAP)
    for r in allres:
        buffett.analyze(r, f, treasury[0])
        quant.analyze(r, f)
        banks.analyze(r, f)
        graham.analyze(r, f)
    quant.add_headquarters(allres)
    insiders.add(allres, as_of, log)
    stress = fdic.analyze(allres, as_of, log)
    results = [r for r in allres if r["mcap"] >= screen.MIN_MCAP]
    quant.rank_magic(results)
    for r in allres:
        r.setdefault("mf_rank", None)
    cutoff = quant.cheap_fifth(results)
    return allres, results, cutoff, stress


def main(argv=None):
    p = argparse.ArgumentParser(prog="screener", description="Lynch, Buffett-Munger, Greenblatt, Piotroski and "
                                "Graham style stock screens")
    p.add_argument("--dir", default=".", help="where to write the Markdown pages (default: here)")
    p.add_argument("--csv", help="also write every screened company to this CSV")
    p.add_argument("--ticker", nargs="*", help="print the metrics for these tickers instead of writing pages")
    args = p.parse_args(argv)
    log = lambda msg: print(msg, file=sys.stderr)

    try:
        market = data.load_market(log)
    except Exception as e:  # noqa: BLE001 - one clear line instead of a traceback
        log(f"Price data unavailable from Nasdaq and the backup ({type(e).__name__}: {e}); the pages are left as they were.")
        sys.exit(1)
    f = data.load_fundamentals(log)
    treasury = data.treasury_10y(log)
    allres, results, cutoff, stress = compute(market, f, treasury, log=log)

    counts = {short: sum(test(r) for r in allres) for short, _, _, test in pages.screens(cutoff)}
    log(f"screened {len(results)} companies (+{len(allres) - len(results)} smaller, for the bank and net-net screens); "
        f"10-year Treasury {treasury[0]:.2%} ({treasury[1]}); picks: "
        + ", ".join(f"{k} {v}" for k, v in counts.items()))

    if args.ticker:
        want = {t.upper() for t in args.ticker}
        for r in allres:
            if r["ticker"].upper() in want:
                print(r)
                print({short: test(r) for short, _, _, test in pages.screens(cutoff)})
        return

    os.makedirs(args.dir, exist_ok=True)
    out = {
        "LYNCH.md": report.page(results),
        "BUFFETT.md": pages.buffett_page(results, treasury),
        "MAGIC.md": quant_pages.magic_page(results, treasury),
        "PIOTROSKI.md": quant_pages.piotroski_page(results, treasury, cutoff),
        "GRAHAM.md": graham.graham_page(allres, results, treasury),
        "BANKS.md": bank_page.banks_page(allres, treasury, stress),
        "README.md": pages.overview(allres, results, treasury, cutoff, stress),
    }
    for name, text in out.items():
        with open(os.path.join(args.dir, name), "w", encoding="utf-8") as fh:
            fh.write(text)
    if args.csv:
        report.write_csv(allres, args.csv)
    selfcheck.snapshot(allres, cutoff, args.dir, log)
    bank_page.record_alerts(stress, args.dir, log)


if __name__ == "__main__":
    main()
