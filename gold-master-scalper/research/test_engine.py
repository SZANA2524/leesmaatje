"""Unit tests for the simulator: exact P/L, spread accounting, SL/TP/timeout, cooldown. Run: python test_engine.py"""
import numpy as np

from engine import Costs, simulate, stats


def sim(t, bid, ask, sig, tp=1.0, sl=1.0, timeout=10_000, slip=0.0, cooldown=0):
    t = np.array(t, np.int64); bid = np.array(bid, float); ask = np.array(ask, float)
    hour = ((t // 3600000) % 24).astype(np.int64); day = (t // 86400000).astype(np.int64)
    return simulate(t, bid, ask, np.array(sig, np.int8), tp, sl, timeout, cooldown, slip, 1.0,
                    np.ones(24, bool), hour, 10000, day, 0.0)


def test_long_tp_includes_spread():
    # enter at ask 100.2; TP needs bid >= 101.2
    e, x, d, p, r = sim([0, 1, 2, 3], [100.0, 101.0, 101.2, 101.3], [100.2, 101.2, 101.4, 101.5], [1, 0, 0, 0])
    assert r[0] == 1 and x[0] == 2 and abs(p[0] - 1.0) < 1e-9


def test_short_sl_with_slippage():
    e, x, d, p, r = sim([0, 1, 2], [100.0, 100.5, 101.0], [100.2, 100.7, 101.2], [-1, 0, 0], slip=0.05)
    # entry 100.0-0.05=99.95, SL at 100.95 -> ask 101.2 triggers, exit 101.25
    assert r[0] == 2 and abs(p[0] - (99.95 - 101.25)) < 1e-9


def test_timeout_and_cooldown():
    e, x, d, p, r = sim([0, 5000, 11000, 12000, 13000, 30000], [100] * 6, [100.2] * 6, [1, 1, 0, 1, 1, 0], cooldown=1500)
    assert r[0] == 3 and x[0] == 2            # timeout at 11s
    assert len(e) == 2 and e[1] == 4          # tick 3 inside cooldown (exit 11000 + 1500)


def test_costs_target():
    c = Costs(eurusd=1.16, commission_rt=7.0, lot=0.01)
    tp = c.tp_for_net_eur(1.0)
    assert abs(tp - 1.23) < 1e-9
    s = stats(np.array([tp]), c)
    assert abs(s["net_eur"] - 1.0) < 1e-9


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f(); print("ok", name)
