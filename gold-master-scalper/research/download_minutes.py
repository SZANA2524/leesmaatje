"""Download Dukascopy XAUUSD 1-minute BID and ASK candles (one file per day per side = 2 requests/day).

Much lighter than tick data (24 requests/day), so it works within Dukascopy's rate limits.
Output: data_m1/XAUUSD_M1_YYYYMMDD.npz with t (ms), bid OHLC, ask OHLC.
Usage: python download_minutes.py 2025-06-02 2026-11-27 [outdir]
"""
import datetime as dt
import lzma
import os
import sys
import time

import numpy as np

from download_ticks import fetch

URL = "https://datafeed.dukascopy.com/datafeed/XAUUSD/{y}/{m:02d}/{d:02d}/{side}_candles_min_1.bi5"
DELAY = float(os.environ.get("DUKA_DELAY", "20"))


def decode(raw, day_ms):
    if not raw:
        return None
    b = lzma.decompress(raw)
    n = len(b) // 24
    a = np.frombuffer(b[: n * 24], dtype=">i4").reshape(n, 6)  # sec, open, close, low, high, vol(float bits)
    t = a[:, 0].astype(np.int64) * 1000 + day_ms
    o, c, lo, hi = (a[:, k].astype(float) * 0.001 for k in (1, 2, 3, 4))
    vol = np.frombuffer(b[: n * 24], dtype=">f4").reshape(n, 6)[:, 5].astype(float)
    return t, o, hi, lo, c, vol


def main(start, end, out):
    os.makedirs(out, exist_ok=True)
    d = start
    while d <= end:
        path = os.path.join(out, f"XAUUSD_M1_{d:%Y%m%d}.npz")
        if d.weekday() != 5 and not os.path.exists(path):
            day_ms = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp() * 1000)
            res = {}
            for side in ("BID", "ASK"):
                res[side] = decode(fetch(URL.format(y=d.year, m=d.month - 1, d=d.day, side=side)), day_ms)
                time.sleep(DELAY)
            if res["BID"] is not None and res["ASK"] is not None:
                tb, *bid = res["BID"]; ta, *ask = res["ASK"]
                vol = bid[4]
                keep = vol > 0  # Dukascopy fills closed-market minutes with flat zero-volume candles
                np.savez_compressed(path, t=tb[keep], bo=bid[0][keep], bh=bid[1][keep], bl=bid[2][keep], bc=bid[3][keep],
                                    ao=ask[0][keep], ah=ask[1][keep], al=ask[2][keep], ac=ask[3][keep], vol=vol[keep])
                print(d, "bars", int(keep.sum()), flush=True)
            else:
                np.savez_compressed(path, t=np.empty(0, np.int64))
                print(d, "empty", flush=True)
        d += dt.timedelta(days=1)


if __name__ == "__main__":
    main(dt.date.fromisoformat(sys.argv[1]), dt.date.fromisoformat(sys.argv[2]),
         sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(__file__), "..", "data_m1"))
