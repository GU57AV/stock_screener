"""python -m lynch [--dir .] [--csv screen.csv] [--ticker AAPL ...]

Writes README.md (overview and companies that do well on both screens), LYNCH.md and BUFFETT.md into --dir.
"""
import argparse
import os
import sys

from . import buffett, data, pages, report, screen


def main(argv=None):
    p = argparse.ArgumentParser(prog="lynch", description="Peter Lynch and Buffett-Munger style stock screens")
    p.add_argument("--dir", default=".", help="where to write README.md, LYNCH.md and BUFFETT.md (default: here)")
    p.add_argument("--csv", help="also write every screened company to this CSV")
    p.add_argument("--ticker", nargs="*", help="print the metrics for these tickers instead of writing pages")
    args = p.parse_args(argv)
    log = lambda msg: print(msg, file=sys.stderr)

    market = data.load_market(log)
    f = data.load_fundamentals(log)
    treasury = data.treasury_10y(log)
    results = screen.run(market, f)
    for r in results:
        buffett.analyze(r, f, treasury[0])
    log(f"screened {len(results)} companies; 10-year Treasury {treasury[0]:.2%} ({treasury[1]}); "
        f"Lynch picks {sum(pages.lynch_pick(r) for r in results)}, "
        f"Buffett-Munger picks {sum(buffett.is_pick(r) for r in results)}, "
        f"both {sum(pages.lynch_pick(r) and buffett.is_pick(r) for r in results)}")

    if args.ticker:
        want = {t.upper() for t in args.ticker}
        for r in results:
            if r["ticker"].upper() in want:
                print(r)
                print("Lynch pick:", pages.lynch_pick(r), " Buffett-Munger pick:", buffett.is_pick(r))
        return

    os.makedirs(args.dir, exist_ok=True)
    for name, text in (("README.md", pages.overview(results, treasury)),
                       ("LYNCH.md", report.page(results)),
                       ("BUFFETT.md", pages.buffett_page(results, treasury))):
        with open(os.path.join(args.dir, name), "w", encoding="utf-8") as fh:
            fh.write(text)
    if args.csv:
        report.write_csv(results, args.csv)


if __name__ == "__main__":
    main()
