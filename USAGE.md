# Running it

Standard-library Python 3.10+, nothing to install.

```
python -m lynch --csv screen.csv         # writes README.md, LYNCH.md, BUFFETT.md (--dir to put them elsewhere)
python -m lynch --ticker AAPL LULU       # every metric for a few tickers
```

Data: SEC EDGAR XBRL frames (fundamentals), the Nasdaq stock screener (prices, market values, sectors) and the
US Treasury's daily yield curve (10-year yield, for the Buffett-Munger price test). Downloads
are cached in `.cache/` (`LYNCH_CACHE` to move it). SEC wants a User-Agent naming the caller: set `SEC_USER_AGENT`,
e.g. `lynch-screen you@example.com`. A full run takes under a minute.

`.github/workflows/screen.yml` reruns it after every US trading day and commits the three pages; the full table is
the `screen-csv` artifact on each run. The method and each column are explained at the bottom of
[LYNCH.md](LYNCH.md) and [BUFFETT.md](BUFFETT.md).

| File | Does |
|---|---|
| `lynch/fetch.py` | HTTP with an on-disk cache, SEC rate limit, retries |
| `lynch/data.py` | which SEC frames to fetch, Nasdaq prices, CIK ↔ ticker |
| `lynch/screen.py` | the Lynch metrics, categories, score and the pick rule |
| `lynch/buffett.py` | the Buffett-Munger metrics, score and pick rule |
| `lynch/report.py` | the Lynch page (LYNCH.md) and the CSV |
| `lynch/pages.py` | the Buffett-Munger page (BUFFETT.md) and the overview with both lists (README.md) |
