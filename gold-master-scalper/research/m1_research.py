"""Walk-forward research on real Dukascopy 1-minute BID/ASK candles (same strategies as the Pine version).

Execution model (per trade, 0.01 lot = 1 oz):
  signal on bar close i  ->  enter at bar i+1 OPEN (BUY at ask open, SELL at bid open) + slippage
  BUY : TP when bid HIGH >= entry + tp ; SL when bid LOW <= entry - sl   (short mirrored on ASK)
  same bar touches both -> 'pess' assumes SL first, 'opt' assumes TP first (truth lies between)
  time exit at bar close after N bars. Commission $0.07/trade, slippage $0.02 on market fills.
The spread is real (Dukascopy bid vs ask candles). Only out-of-sample (next-week) results count.

Usage: python m1_research.py [--data ../data_m1] [--out ../results/m1_real]
"""
import argparse
import glob
import itertools
import json
import os

import numpy as np
from numba import njit

from engine import Costs, stats


def load(data_dir):
    parts = []
    for f in sorted(glob.glob(os.path.join(data_dir, "XAUUSD_M1_*.npz"))):
        z = np.load(f)
        if len(z["t"]) == 0:
            continue
        parts.append({k: z[k] for k in z.files})
    d = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    return d


@njit(cache=True)
def ema(x, n):
    out = np.empty_like(x); a = 2.0 / (n + 1); out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


@njit(cache=True)
def roll_max(x, n):
    out = np.empty_like(x)
    for i in range(len(x)):
        out[i] = x[max(0, i - n + 1): i + 1].max()
    return out


@njit(cache=True)
def roll_min(x, n):
    out = np.empty_like(x)
    for i in range(len(x)):
        out[i] = x[max(0, i - n + 1): i + 1].min()
    return out


def signals(D, strat, p):
    mc = 0.5 * (D["bc"] + D["ac"]); mh = 0.5 * (D["bh"] + D["ah"]); ml = 0.5 * (D["bl"] + D["al"])
    vol = roll_max(mh, p["vol_n"]) - roll_min(ml, p["vol_n"])
    ok = (vol >= 1.0) & (vol <= 25.0)
    s = np.zeros(len(mc), np.int8)
    if strat in ("momentum", "momentum_trend"):
        L = p["look"]; mv = np.zeros_like(mc); mv[L:] = mc[L:] - mc[:-L]
        up = mv > p["k"] * vol; dn = mv < -p["k"] * vol
    if strat in ("mean_reversion", "trend_pullback"):
        dev = mc - ema(mc, p["fast"])
        up = dev < -p["k"] * vol; dn = dev > p["k"] * vol
    if strat in ("trend_pullback", "momentum_trend"):
        sl_ = ema(mc, p["slow"]); b = max(1, p["slow"] // 3)
        slope = np.zeros_like(mc); slope[b:] = sl_[b:] - sl_[:-b]
        thr = 0.1 * vol if strat == "trend_pullback" else 0.0
        up &= slope > thr; dn &= slope < -thr
    if strat == "breakout":
        n = p["box"]
        hi = np.roll(roll_max(mh, n), 1); lo = np.roll(roll_min(ml, n), 1)
        tight = (hi - lo) < p["frac"] * vol
        up = tight & (mc > hi); dn = tight & (mc < lo)
    if strat == "random":
        r = np.random.default_rng(p["seed"]).random(len(mc))
        up = r < 0.01; dn = (r >= 0.01) & (r < 0.02)
    s[ok & up] = 1; s[ok & dn] = -1
    return s


@njit(cache=True)
def sim_bars(t, bo, bh, bl, bc, ao, ah, al, ac, sig, hour_ok, tp, sl, tbars, slip, max_spread, pess):
    n = len(t)
    pnl = np.empty(n); ent = np.empty(n, np.int64); k = 0
    i = 0
    while i < n - 2:
        s = sig[i]
        h = (t[i + 1] // 3600000) % 24
        if s == 0 or not hour_ok[h] or (ao[i + 1] - bo[i + 1]) > max_spread or t[i + 1] - t[i] > 120000:
            i += 1
            continue
        j = i + 1
        if s > 0:
            e = ao[j] + slip; tpl = e + tp; sll = e - sl
        else:
            e = bo[j] - slip; tpl = e - tp; sll = e + sl
        res = 0.0; done = False
        while j < n:
            if j > i + 1 and t[j] - t[j - 1] > 1800000:   # market gap -> exit at open
                res = (bo[j] - slip - e) if s > 0 else (e - ao[j] - slip); done = True; break
            if s > 0:
                hit_tp = bh[j] >= tpl; hit_sl = bl[j] <= sll
            else:
                hit_tp = al[j] <= tpl; hit_sl = ah[j] >= sll
            if hit_tp and hit_sl:
                res = -sl - slip if pess else tp
                done = True; break
            if hit_sl:
                # gap through the stop on the open
                if s > 0:
                    fill = min(sll, bo[j]) if j > i + 1 else sll
                    res = fill - slip - e
                else:
                    fill = max(sll, ao[j]) if j > i + 1 else sll
                    res = e - fill - slip
                done = True; break
            if hit_tp:
                res = tp; done = True; break
            if j - (i + 1) + 1 >= tbars:
                res = (bc[j] - slip - e) if s > 0 else (e - ac[j] - slip); done = True; break
            j += 1
        if not done:
            break
        pnl[k] = res; ent[k] = i + 1; k += 1
        i = j + 1   # next signal evaluated after the exit bar
    return pnl[:k], ent[:k]


GRIDS = {
    "momentum": dict(vol_n=[5, 15], look=[1, 3], k=[0.4, 0.6, 0.8]),
    "mean_reversion": dict(vol_n=[5, 15], fast=[3, 10], k=[0.3, 0.5, 0.7]),
    "breakout": dict(vol_n=[15, 30], box=[3, 10], frac=[0.3, 0.5]),
    "trend_pullback": dict(vol_n=[5, 15], fast=[3, 10], slow=[15, 60], k=[0.2, 0.4]),
    "momentum_trend": dict(vol_n=[5, 15], look=[1, 3], k=[0.4, 0.6], slow=[15, 60]),
}
EXITS = dict(sl_mult=[1.0, 2.0], tbars=[10, 60])
SESSIONS = {"07-20": range(7, 20), "kz": [7, 8, 13, 14, 15]}  # kz = London open + NY open only


def combos(g):
    for v in itertools.product(*g.values()):
        yield dict(zip(g.keys(), v))


def run(D, idx, strat, p, ex, sess, costs, target, pess):
    sig = signals(D, strat, p)
    ho = np.array([h in SESSIONS[sess] for h in range(24)])
    tp = costs.tp_for_net_eur(target)
    a, b = idx
    sl = (lambda x: x[a:b])
    pnl, ent = sim_bars(sl(D["t"]), sl(D["bo"]), sl(D["bh"]), sl(D["bl"]), sl(D["bc"]), sl(D["ao"]), sl(D["ah"]),
                        sl(D["al"]), sl(D["ac"]), sl(sig), ho, tp, tp * ex["sl_mult"], ex["tbars"], costs.slip, 0.6, pess)
    return pnl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(os.path.dirname(__file__), "..", "data_m1"))
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "results", "m1_real"))
    ap.add_argument("--train-weeks", type=int, default=4)
    ap.add_argument("--targets", default="1,3")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    D = load(a.data)
    t = D["t"]
    spread = D["ac"] - D["bc"]
    wk = (t - 4 * 86400000) // (7 * 86400000)          # ISO-ish week id (Monday start)
    weeks = np.unique(wk)
    bounds = {w: (np.searchsorted(wk, w), np.searchsorted(wk, w, side="right")) for w in weeks}
    costs = Costs()
    _, per_day = np.unique(t // 86400000, return_counts=True)
    days = int((per_day >= 60).sum())
    rep = dict(bars=int(len(t)), days=int(days), first=str(np.datetime64(int(t[0]), "ms")),
               last=str(np.datetime64(int(t[-1]), "ms")),
               spread_median=float(np.median(spread)), spread_p90=float(np.percentile(spread, 90)), results={})
    print(json.dumps({k: v for k, v in rep.items() if k != "results"}), flush=True)

    for target in [float(x) for x in a.targets.split(",")]:
        for sess in SESSIONS:
            for strat in list(GRIDS) + ["random"]:
                grid = GRIDS.get(strat, {"vol_n": [5], "seed": [1]})
                oos = {True: [], False: []}; pos_weeks = 0; n_weeks = 0; chosen = []
                for wi in range(a.train_weeks, len(weeks)):
                    tr = (bounds[weeks[wi - a.train_weeks]][0], bounds[weeks[wi - 1]][1])
                    te = bounds[weeks[wi]]
                    best, bs = None, -1e18
                    for p in combos(grid):
                        for ex in combos(EXITS):
                            pnl = run(D, tr, strat, p, ex, sess, costs, target, True)
                            if len(pnl) < 20:
                                continue
                            sc = stats(pnl, costs)["net_eur"]
                            if sc > bs:
                                bs, best = sc, (p, ex)
                    if best is None:
                        continue
                    for pess in (True, False):
                        oos[pess].append(run(D, te, strat, best[0], best[1], sess, costs, target, pess))
                    wk_net = stats(oos[True][-1], costs)["net_eur"]
                    n_weeks += 1; pos_weeks += wk_net > 0
                    chosen.append(dict(week=str(np.datetime64(int(t[te[0]]), "D")), params=best[0], exits=best[1],
                                       is_net=bs, oos_net_pess=wk_net))
                ndays_te = days * n_weeks / max(1, len(weeks))
                s_p = stats(np.concatenate(oos[True]) if oos[True] else np.array([]), costs, days=ndays_te)
                s_o = stats(np.concatenate(oos[False]) if oos[False] else np.array([]), costs, days=ndays_te)
                key = f"target{target:g}_{sess}_{strat}"
                rep["results"][key] = dict(oos_pess=s_p, oos_opt=s_o, pos_weeks=pos_weeks, n_weeks=n_weeks, folds=chosen)
                print(f"{key:40s} n={s_p['trades']:5d} t/d={s_p['trades_per_day']:5.1f} wr={s_p['winrate']:.2f} "
                      f"PF={s_p['pf']:.2f}/{s_o['pf']:.2f} exp={s_p['exp_eur']:+.3f}/{s_o['exp_eur']:+.3f} "
                      f"net={s_p['net_eur']:+8.1f}/{s_o['net_eur']:+8.1f} DD={s_p['maxdd_eur']:.0f} "
                      f"weeks+={pos_weeks}/{n_weeks}", flush=True)
    with open(os.path.join(a.out, "walkforward_m1.json"), "w") as f:
        json.dump(rep, f, indent=1, default=float)


if __name__ == "__main__":
    main()
