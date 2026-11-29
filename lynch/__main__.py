"""python -m lynch [--out README.md] [--csv screen.csv] [--ticker AAPL ...]"""
import argparse
import sys

from . import data, report, screen


def main(argv=None):
    p = argparse.ArgumentParser(prog="lynch", description="Peter Lynch-style stock screen")
    p.add_argument("--out", help="write the Markdown page here (default: stdout)")
    p.add_argument("--csv", help="also write every screened company to this CSV")
    p.add_argument("--ticker", nargs="*", help="print the metrics for these tickers instead of the page")
    args = p.parse_args(argv)
    log = lambda msg: print(msg, file=sys.stderr)

    market = data.load_market(log)
    f = data.load_fundamentals(log)
    results = screen.run(market, f)
    log(f"screened {len(results)} companies, {sum(screen.is_pick(r) for r in results)} picks")

    if args.ticker:
        want = {t.upper() for t in args.ticker}
        for r in results:
            if r["ticker"].upper() in want:
                print({k: v for k, v in r.items()})
                print("pick:", screen.is_pick(r))
        return

    text = report.page(results)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(text)
    if args.csv:
        report.write_csv(results, args.csv)


if __name__ == "__main__":
    main()
