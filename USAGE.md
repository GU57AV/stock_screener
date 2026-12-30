# Running it

Standard-library Python 3.10+, nothing to install.

```
python -m screener --csv screen.csv         # writes the seven pages (--dir to put them elsewhere)
python -m screener --ticker AAPL LULU       # every metric for a few tickers
python -m screener.selfcheck                # backtest + live record + data coverage, writes SELFCHECK.md
```

Data: SEC EDGAR XBRL frames (fundamentals), SEC's quarterly Insider Transactions Data Sets (Form 4 purchases and
sales by officers and directors), share counts and industry codes from the same
filings (market values, sectors), Yahoo Finance (prices), the
US Treasury's daily yield curve (10-year yield, for the Buffett-Munger price test) and, for the self-check only,
monthly price history from Yahoo Finance's chart API. Downloads are cached in `.cache/` (`LYNCH_CACHE` to move it).
SEC wants a User-Agent naming the caller: set `SEC_USER_AGENT`, e.g. `stock_screener you@example.com` (on GitHub, a
repository secret, so it's masked in the public run logs). A screen
run takes about a minute; the first self-check run about ten (later ones reuse the cache).

Workflows:
- `.github/workflows/screen.yml`, after every US trading day: reruns the screens, commits the pages and, once a
  week, a snapshot of the pick lists in `history/` (for the live record). The full table is the `screen-csv`
  artifact on each run.
- `.github/workflows/selfcheck.yml`, Sunday mornings: writes [SELFCHECK.md](SELFCHECK.md).

Each page explains its method and columns at the bottom.

| File | Does |
|---|---|
| `screener/fetch.py` | HTTP with an on-disk cache, SEC rate limit, retries |
| `screener/data.py` | which SEC frames to fetch (and, for the backtest, which were filed by a past date), CIK ↔ ticker, Treasury yield |
| `screener/screen.py` | Lynch metrics, categories, score and pick rule |
| `screener/buffett.py` | Buffett-Munger metrics, score and pick rule |
| `screener/quant.py` | Magic Formula, Piotroski F-score, net-net figures, Altman Z |
| `screener/banks.py`, `screener/bank_page.py` | the bank screen (price to tangible book) and BANKS.md |
| `screener/market.py` | prices (Yahoo), market values (share counts from filings, every share class and ADR ratio) and sectors (SEC industry codes) |
| `screener/insiders.py` | insider open-market buying and selling from SEC's Form 4 data sets |
| `screener/report.py` | LYNCH.md and the CSV |
| `screener/pages.py` | BUFFETT.md and the overview (README.md) |
| `screener/quant_pages.py` | MAGIC.md, PIOTROSKI.md |
| `screener/graham.py` | Graham's enterprising-investor screen and GRAHAM.md (with net-nets for reference) |
| `screener/selfcheck.py` | the self-check: backtest, live record, score diagnostics, SELFCHECK.md |
| `screener/__main__.py` | runs everything, writes the pages and the weekly snapshot |
