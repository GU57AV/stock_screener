# Running it

Standard-library Python 3.10+, nothing to install.

```
python -m lynch                          # Markdown page to stdout
python -m lynch --out README.md --csv screen.csv
python -m lynch --ticker AAPL LULU       # every metric for a few tickers
```

Data: SEC EDGAR XBRL frames (fundamentals) and the Nasdaq stock screener (prices, market values, sectors). Downloads
are cached in `.cache/` (`LYNCH_CACHE` to move it). SEC wants a User-Agent naming the caller: set `SEC_USER_AGENT`,
e.g. `lynch-screen you@example.com`. A full run takes under a minute.

`.github/workflows/screen.yml` reruns it after every US trading day and commits `README.md`; the full table is the
`screen-csv` artifact on each run. The method and each column are explained at the bottom of [README.md](README.md).

| File | Does |
|---|---|
| `lynch/fetch.py` | HTTP with an on-disk cache, SEC rate limit, retries |
| `lynch/data.py` | which SEC frames to fetch, Nasdaq prices, CIK ↔ ticker |
| `lynch/screen.py` | the Lynch metrics, categories, score and the pick rule |
| `lynch/report.py` | the Markdown page and the CSV |
