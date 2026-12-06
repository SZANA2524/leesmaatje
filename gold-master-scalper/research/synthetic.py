"""Synthetic XAUUSD tick generator = NULL MODEL (no predictable direction by construction).

Purpose: verify the engine and show the pure cost drag. A strategy that looks profitable
out-of-sample on this data would indicate a bug or look-ahead bias. These results are
NOT evidence about the real gold market.

Realism: session-dependent tick rate (Asia low, London/NY high), volatility clustering
(GARCH-like), price quantised to 0.01, variable spread 0.15-0.35 normally, wider at rollover.
"""
import datetime as dt
import os
import sys

import numpy as np
from numba import njit

RATE = np.array([1.0, 1.0, 1.2, 1.2, 1.0, 1.0, 1.5, 2.5, 3.5, 3.5, 3.0, 2.8,
                 3.5, 4.5, 4.5, 4.0, 3.5, 3.0, 2.5, 2.0, 1.5, 0.8, 0.4, 0.8])  # ticks/s per UTC hour


@njit(cache=True)
def _gen(n_sec_start, seed, price0, rate):
    np.random.seed(seed)
    cap = 600000
    t = np.empty(cap, np.int64); bid = np.empty(cap); ask = np.empty(cap)
    k = 0
    p = price0
    h2 = 1.0  # variance multiplier (clustering)
    ms = n_sec_start * 1000
    end = ms + 86400000
    while ms < end and k < cap:
        hour = (ms // 3600000) % 24
        lam = rate[hour]
        ms += int(np.random.exponential(1000.0 / lam)) + 1
        # GARCH-like variance multiplier
        z = np.random.standard_normal()
        h2 = 0.02 + 0.97 * h2 + 0.01 * z * z
        sd = 0.075 * np.sqrt(h2) * np.sqrt(4.0 / max(lam, 0.4)) ** 0.5
        p += sd * z
        mid = np.round(p * 100.0) / 100.0
        base = 0.20 if (hour < 21 or hour > 22) else 0.55
        spr = np.round((base + 0.05 * np.random.standard_normal() ** 2) * 100.0) / 100.0
        half = np.floor(spr * 50.0) / 100.0
        t[k] = ms; bid[k] = mid - half; ask[k] = mid - half + spr
        k += 1
    return t[:k], bid[:k], ask[:k], p


def main(start, ndays, out, seed=7):
    os.makedirs(out, exist_ok=True)
    d = dt.date.fromisoformat(start)
    p = 4000.0
    made = 0
    while made < ndays:
        if d.weekday() < 5:
            s = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())
            t, b, a, p = _gen(s, seed + made, p, RATE)
            np.savez_compressed(os.path.join(out, f"XAUUSD_{d:%Y%m%d}.npz"), t=t, bid=b, ask=a)
            made += 1
        d += dt.timedelta(days=1)
    print("generated", made, "days ->", out)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
