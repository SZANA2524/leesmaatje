"""Walk-forward research for GOLD MASTER SCALPER AI.

For every candidate strategy:
  1. Rolling walk-forward: optimise on TRAIN weeks (grid search, objective = net EUR with a
     minimum trade count), apply the chosen parameters UNCHANGED to the next TEST week.
  2. Concatenate all TEST weeks -> out-of-sample (OOS) performance. Only OOS counts.
  3. Stress test the OOS run: +0.10 spread and 3x slippage.
  4. Control: random entries with the same exits must lose roughly the cost per trade.

Usage: python run_research.py --data ../data --out ../results/real --train-weeks 3
"""
import argparse
import itertools
import json
import os
import time

import numpy as np

from engine import Costs, Market, load_days, simulate, stats
from strategies import STRATEGIES

GRIDS = {
    "momentum": dict(look_s=[5, 15, 30], k=[0.3, 0.5, 0.7]),
    "mean_reversion": dict(tau_s=[30, 120], k=[0.3, 0.5, 0.7]),
    "breakout": dict(box_s=[60, 180], max_box_frac=[0.3, 0.5]),
    "trend_pullback": dict(slow_s=[600, 1800], tau_s=[30, 90], k=[0.2, 0.4]),
    "momentum_trend": dict(look_s=[10, 30], k=[0.4, 0.6], slow_s=[900]),
}
EXIT_GRID = dict(sl_mult=[1.0, 2.0, 4.0], timeout_s=[300, 1800])
FIXED = dict(vol_s=300, min_vol=1.0)
HOURS_OK = np.array([h in range(7, 20) for h in range(24)])  # UTC 07-20: London + NY


def run(m: Market, strat, params, exitp, costs: Costs, max_spread=0.40):
    sig = STRATEGIES[strat](m, **params, **FIXED)
    tp = costs.tp_for_net_eur(1.0)
    bid, ask = m.bid, m.ask
    if costs.extra_spread:
        bid = bid - costs.extra_spread / 2; ask = ask + costs.extra_spread / 2
    e, x, d, pnl, r = simulate(m.t, bid, ask, sig, tp, tp * exitp["sl_mult"], exitp["timeout_s"] * 1000,
                               5000, costs.slip, max_spread + costs.extra_spread, HOURS_OK, m.utc_hour,
                               10_000, m.day_id, 0.0)
    return pnl, r, e


def combos(grid):
    keys = list(grid)
    for vals in itertools.product(*[grid[k] for k in keys]):
        yield dict(zip(keys, vals))


def weeks_of(days):
    import datetime as dt
    out = {}
    for d in days:
        y, w, _ = dt.date(int(d[:4]), int(d[4:6]), int(d[6:])).isocalendar()
        out.setdefault((y, w), []).append(d)
    return [sorted(v) for _, v in sorted(out.items())]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(os.path.dirname(__file__), "..", "data"))
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "results", "real"))
    ap.add_argument("--train-weeks", type=int, default=3)
    ap.add_argument("--min-trades-per-day", type=float, default=5)
    ap.add_argument("--strategies", default=",".join(GRIDS))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    t, bid, ask, days = load_days(data_dir=a.data)
    full = Market(t, bid, ask, days)
    wk = weeks_of(days)
    print(f"data: {len(days)} days, {len(wk)} weeks, {len(t):,} ticks")
    base = Costs()
    print(f"TP distance for EUR 1 net: {base.tp_for_net_eur(1.0):.3f} USD/oz")

    report = {"days": len(days), "first": days[0], "last": days[-1], "ticks": int(len(t)),
              "tp_px": base.tp_for_net_eur(1.0), "costs": base.__dict__, "strategies": {}}

    for strat in a.strategies.split(","):
        t0 = time.time()
        folds = []
        oos_pnl, oos_stress = [], []
        for i in range(a.train_weeks, len(wk)):
            tr_days = [d for w in wk[i - a.train_weeks:i] for d in w]
            te_days = wk[i]
            mtr = full.slice(tr_days[0], tr_days[-1])
            mte = full.slice(te_days[0], te_days[-1])
            best, best_score = None, -1e18
            for p in combos(GRIDS[strat]):
                for ex in combos(EXIT_GRID):
                    pnl, _, _ = run(mtr, strat, p, ex, base)
                    s = stats(pnl, base, days=len(tr_days))
                    if s["trades"] < a.min_trades_per_day * len(tr_days):
                        continue
                    if s["net_eur"] > best_score:
                        best_score, best = s["net_eur"], (p, ex, s)
            if best is None:
                folds.append(dict(test=te_days[0], skipped=True))
                continue
            p, ex, s_tr = best
            pnl, r, _ = run(mte, strat, p, ex, base)
            stress = Costs(slip=base.slip * 3, extra_spread=0.10)
            pnl_s, _, _ = run(mte, strat, p, ex, stress)
            s_te = stats(pnl, base, days=len(te_days))
            oos_pnl.append(pnl); oos_stress.append(pnl_s)
            folds.append(dict(test=te_days[0], params=p, exits=ex, train=s_tr, test_stats=s_te,
                              test_stress=stats(pnl_s, stress, days=len(te_days)),
                              tp_hits=int((r == 1).sum()), sl_hits=int((r == 2).sum()), timeouts=int((r == 3).sum())))
            print(f"  {strat} test {te_days[0]}: IS net {s_tr['net_eur']:8.1f}  OOS net {s_te['net_eur']:8.1f} "
                  f"(n={s_te['trades']}, wr={s_te['winrate']:.2f}, pf={s_te['pf']:.2f}) {p} {ex}", flush=True)
        n_test_days = sum(len(wk[i]) for i in range(a.train_weeks, len(wk)))
        oos = stats(np.concatenate(oos_pnl) if oos_pnl else np.array([]), base, days=n_test_days)
        oos_s = stats(np.concatenate(oos_stress) if oos_stress else np.array([]),
                      Costs(slip=base.slip * 3, extra_spread=0.10), days=n_test_days)
        report["strategies"][strat] = dict(oos=oos, oos_stress=oos_s, folds=folds)
        print(f"== {strat}: OOS {oos} | stress net {oos_s['net_eur']:.1f}  ({time.time()-t0:.0f}s)", flush=True)

    # control: random entries, symmetric exits, whole period
    ctrl = {}
    for slm in (1.0, 4.0):
        pnl, r, _ = run(full, "random", dict(p=0.0005, seed=1), dict(sl_mult=slm, timeout_s=1800), base)
        ctrl[f"sl_mult_{slm}"] = stats(pnl, base, days=len(days))
    report["control_random"] = ctrl
    print("control random:", json.dumps(ctrl, indent=1))

    with open(os.path.join(a.out, "walkforward.json"), "w") as f:
        json.dump(report, f, indent=1, default=float)


if __name__ == "__main__":
    main()
