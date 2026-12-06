"""Download XAUUSD tick data from Dukascopy's public datafeed (free, no account).

Polite downloader: sequential requests, fixed delay, exponential backoff on HTTP 429.
Output: one compressed .npz per day with arrays t (ms since epoch, int64), bid, ask (float64).

Usage: python download_ticks.py 2025-09-01 2025-11-30 [outdir]
Note: Dukascopy URL months are 0-based. Prices for XAUUSD are stored as int * 0.001.
"""
import datetime as dt
import lzma
import os
import struct
import sys
import time
import urllib.error
import urllib.request

import numpy as np

BASE = "https://datafeed.dukascopy.com/datafeed/XAUUSD/{y}/{m:02d}/{d:02d}/{h:02d}h_ticks.bi5"
POINT = 0.001
DELAY = float(os.environ.get("DUKA_DELAY", "1.0"))


def fetch(url, max_tries=8):
    wait = 30.0
    for _ in range(max_tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return b""
            if e.code == 429 or e.code >= 500:
                print(f"  HTTP {e.code}, backoff {wait:.0f}s", flush=True)
                time.sleep(wait)
                wait = min(wait * 2, 900)
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"  net error {e}, retry", flush=True)
            time.sleep(10)
    raise RuntimeError(f"failed {url}")


def decode(raw, hour_start_ms):
    if not raw:
        return np.empty((0, 3))
    d = lzma.decompress(raw)
    n = len(d) // 20
    arr = np.frombuffer(d[: n * 20], dtype=">u4").reshape(n, 5)
    ms = arr[:, 0].astype(np.int64) + hour_start_ms
    ask = arr[:, 1].astype(np.float64) * POINT
    bid = arr[:, 2].astype(np.float64) * POINT
    return np.column_stack([ms, bid, ask])


def day(date, outdir):
    path = os.path.join(outdir, f"XAUUSD_{date:%Y%m%d}.npz")
    if os.path.exists(path) or date.weekday() == 5:  # Saturday: market closed
        return
    parts = []
    for h in range(24):
        url = BASE.format(y=date.year, m=date.month - 1, d=date.day, h=h)
        hs = int(dt.datetime(date.year, date.month, date.day, h, tzinfo=dt.timezone.utc).timestamp() * 1000)
        parts.append(decode(fetch(url), hs))
        time.sleep(DELAY)
    a = np.concatenate(parts) if parts else np.empty((0, 3))
    np.savez_compressed(path, t=a[:, 0].astype(np.int64), bid=a[:, 1], ask=a[:, 2])
    print(f"{date} ticks={len(a)}", flush=True)


if __name__ == "__main__":
    start = dt.date.fromisoformat(sys.argv[1])
    end = dt.date.fromisoformat(sys.argv[2])
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(__file__), "..", "data")
    os.makedirs(out, exist_ok=True)
    d = start
    while d <= end:
        day(d, out)
        d += dt.timedelta(days=1)
