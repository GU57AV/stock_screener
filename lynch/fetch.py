"""HTTP with a small on-disk cache. Standard library only.

SEC asks automated clients to send a User-Agent that identifies them and to stay under 10 requests a second
(https://www.sec.gov/os/accessing-edgar-data). Set SEC_USER_AGENT to something like "lynch-screen you@example.com".
"""
import gzip
import hashlib
import json
import os
import time
import urllib.error
import urllib.request

CACHE_DIR = os.environ.get("LYNCH_CACHE", ".cache")
SEC_UA = os.environ.get("SEC_USER_AGENT", "lynch-screen stock screener research@example.com")
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

_last_sec_call = 0.0


class NotFound(Exception):
    pass


def _cache_path(url):
    return os.path.join(CACHE_DIR, hashlib.sha1(url.encode()).hexdigest() + ".json")


def get_json(url, max_age_hours=20.0, sec=False, retries=4, text=False):
    """GET a JSON document (or, with text=True, plain text), reusing a cached copy younger than max_age_hours.
    404 raises NotFound (and is cached)."""
    global _last_sec_call
    path = _cache_path(url)
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age_hours * 3600:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        if doc == {"__notfound__": True}:
            raise NotFound(url)
        return doc["__text__"] if text else doc

    headers = {
        "User-Agent": SEC_UA if sec else BROWSER_UA,
        "Accept": "text/csv, text/plain, */*" if text else "application/json",
        "Accept-Encoding": "gzip",
    }
    delay = 2.0
    for attempt in range(retries + 1):
        if sec:  # stay well under 10 requests/second
            wait = 0.15 - (time.time() - _last_sec_call)
            if wait > 0:
                time.sleep(wait)
            _last_sec_call = time.time()
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
            doc = {"__text__": raw.decode("utf-8-sig")} if text else json.loads(raw)
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                _write(path, {"__notfound__": True})
                raise NotFound(url) from None
            if attempt == retries or e.code not in (403, 429, 500, 502, 503, 504):
                raise
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            if attempt == retries:
                raise
        time.sleep(delay)
        delay *= 2
    _write(path, doc)
    return doc["__text__"] if text else doc


def _write(path, doc):
    os.makedirs(CACHE_DIR, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f)
    os.replace(tmp, path)
