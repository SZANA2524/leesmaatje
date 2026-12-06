"""Candidate entry strategies. Each returns an int8 signal array (+1 buy, -1 sell, 0 none).

All windows are causal and time-based so the MQL5 EA can replicate them tick-by-tick.
Volatility unit `vol` = trailing range (max-min of mid) over `vol_s` seconds.
"""
import numpy as np

from engine import Market


def _vol(m: Market, vol_s):
    hi, lo = m.rng(vol_s)
    return hi - lo


def momentum(m: Market, look_s=10, k=0.6, vol_s=300, min_vol=1.0, **_):
    """S1 tick momentum: mid moved > k*vol in the last look_s seconds -> follow it."""
    j = m.back(look_s)
    move = m.mid - m.mid[j]
    vol = _vol(m, vol_s)
    ok = vol >= min_vol
    s = np.zeros(len(m.t), np.int8)
    s[ok & (move > k * vol)] = 1
    s[ok & (move < -k * vol)] = -1
    return s


def mean_reversion(m: Market, tau_s=60, k=0.5, vol_s=300, min_vol=1.0, **_):
    """S2 mean reversion: mid stretched > k*vol away from EMA(tau) -> fade."""
    dev = m.mid - m.ema(tau_s)
    vol = _vol(m, vol_s)
    ok = vol >= min_vol
    s = np.zeros(len(m.t), np.int8)
    s[ok & (dev < -k * vol)] = 1
    s[ok & (dev > k * vol)] = -1
    return s


def breakout(m: Market, box_s=120, vol_s=300, max_box_frac=0.5, min_vol=1.0, **_):
    """S3 micro breakout: price breaks the high/low of the previous box_s seconds,
    where the box was tight (box range < max_box_frac * vol over vol_s)."""
    hi, lo = m.rng(box_s)
    # box of the *previous* tick (exclude current price from its own breakout level)
    phi = np.concatenate([[hi[0]], hi[:-1]]); plo = np.concatenate([[lo[0]], lo[:-1]])
    vol = _vol(m, vol_s)
    tight = (phi - plo) < max_box_frac * vol
    ok = (vol >= min_vol) & tight
    s = np.zeros(len(m.t), np.int8)
    s[ok & (m.mid > phi)] = 1
    s[ok & (m.mid < plo)] = -1
    return s


def trend_pullback(m: Market, slow_s=900, tau_s=30, k=0.3, vol_s=300, min_vol=1.0, **_):
    """S4 trend following with pullback entry: trade in the direction of EMA(slow) slope,
    enter when the short EMA deviation shows a pullback of k*vol against that trend."""
    slow = m.ema(slow_s)
    j = m.back(slow_s / 3)
    slope = slow - slow[j]
    dev = m.mid - m.ema(tau_s)
    vol = _vol(m, vol_s)
    ok = vol >= min_vol
    s = np.zeros(len(m.t), np.int8)
    s[ok & (slope > 0.1 * vol) & (dev < -k * vol)] = 1
    s[ok & (slope < -0.1 * vol) & (dev > k * vol)] = -1
    return s


def momentum_trend(m: Market, look_s=10, k=0.6, slow_s=900, vol_s=300, min_vol=1.0, **_):
    """S5 hybrid: tick momentum only in the direction of the slow EMA slope."""
    base = momentum(m, look_s=look_s, k=k, vol_s=vol_s, min_vol=min_vol)
    slow = m.ema(slow_s)
    j = m.back(slow_s / 3)
    slope = slow - slow[j]
    base[(base > 0) & (slope <= 0)] = 0
    base[(base < 0) & (slope >= 0)] = 0
    return base


def random_entry(m: Market, p=0.001, seed=0, **_):
    """Control: random direction at random times. Any real strategy must beat this."""
    r = np.random.default_rng(seed)
    s = np.zeros(len(m.t), np.int8)
    hit = r.random(len(m.t)) < p
    s[hit] = r.choice(np.array([-1, 1], np.int8), hit.sum())
    return s


STRATEGIES = {
    "momentum": momentum,
    "mean_reversion": mean_reversion,
    "breakout": breakout,
    "trend_pullback": trend_pullback,
    "momentum_trend": momentum_trend,
    "random": random_entry,
}
