"""Tick-level backtest engine for GOLD MASTER SCALPER AI research.

Design goals
- Every entry/exit is evaluated on real bid/ask ticks (no bar interpolation).
- Long: enter at ask (+slippage), exit at bid. Short: enter at bid (-slippage), exit at ask.
  The spread is therefore paid on every trade, exactly like on a live account.
- Take-profit is a limit (no slippage); stop-loss and time-exit are market orders (slippage applied).
- One position at a time (the EA default), optional cooldown after each trade.
- Costs: commission per lot round-turn (USD), slippage in price units, EURUSD conversion.

All signal logic is expressed with causal, time-based windows so it can be replicated 1:1 in MQL5.
"""
from __future__ import annotations

import glob
import os
from dataclasses import dataclass, field

import numpy as np
from numba import njit

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


# --------------------------------------------------------------------------- data
def load_days(start: str | None = None, end: str | None = None, data_dir: str = DATA_DIR):
    files = sorted(glob.glob(os.path.join(data_dir, "XAUUSD_*.npz")))
    ts, bs, as_, days = [], [], [], []
    for f in files:
        d = os.path.basename(f)[7:15]
        if start and d < start.replace("-", ""):
            continue
        if end and d > end.replace("-", ""):
            continue
        z = np.load(f)
        if len(z["t"]) == 0:
            continue
        ts.append(z["t"]); bs.append(z["bid"]); as_.append(z["ask"]); days.append(d)
    t = np.concatenate(ts); bid = np.concatenate(bs); ask = np.concatenate(as_)
    o = np.argsort(t, kind="stable")
    return t[o], bid[o], ask[o], days


# --------------------------------------------------------------------------- features
def idx_back(t: np.ndarray, seconds: float) -> np.ndarray:
    """Index of the first tick with time >= t[i] - seconds (causal window start)."""
    return np.searchsorted(t, t - int(seconds * 1000), side="left")


@njit(cache=True)
def ema_time(t, x, tau_s):
    """Continuous-time EMA (time constant tau seconds) -> identical in MQL5."""
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        dt = (t[i] - t[i - 1]) / 1000.0
        a = 1.0 - np.exp(-dt / tau_s)
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


@njit(cache=True)
def rolling_range(t, x, win_ms):
    """max-min of x over the trailing window (monotonic deques) -> 'micro ATR'."""
    n = len(x)
    hi = np.empty(n); lo = np.empty(n)
    dq_max = np.empty(n, np.int64); dq_min = np.empty(n, np.int64)
    h1 = 0; t1 = 0; h2 = 0; t2 = 0
    left = 0
    for i in range(n):
        while t1 > h1 and x[dq_max[t1 - 1]] <= x[i]:
            t1 -= 1
        dq_max[t1] = i; t1 += 1
        while t2 > h2 and x[dq_min[t2 - 1]] >= x[i]:
            t2 -= 1
        dq_min[t2] = i; t2 += 1
        while t[i] - t[left] > win_ms:
            left += 1
        while dq_max[h1] < left:
            h1 += 1
        while dq_min[h2] < left:
            h2 += 1
        hi[i] = x[dq_max[h1]]; lo[i] = x[dq_min[h2]]
    return hi, lo


# --------------------------------------------------------------------------- simulation
@njit(cache=True)
def simulate(t, bid, ask, sig, tp, sl, timeout_ms, cooldown_ms, slip, max_spread,
             hour_ok, utc_hour, max_trades_day, day_id, daily_loss_px):
    """Sequential single-position simulator.

    sig[i] in {-1,0,1}. tp/sl are price distances (USD per oz) measured on the exit side:
      long  : TP when bid >= entry + tp ; SL when bid <= entry - sl
      short : TP when ask <= entry - tp ; SL when ask >= entry + sl
    Returns arrays: entry_idx, exit_idx, direction, pnl_px (price units per 1 oz, before commission), reason
    reason: 1=TP 2=SL 3=timeout
    daily_loss_px: stop trading for the day once cumulative pnl_px <= -daily_loss_px (0 = off)
    """
    n = len(t)
    cap = n // 2 + 1
    e_i = np.empty(cap, np.int64); x_i = np.empty(cap, np.int64)
    dirn = np.empty(cap, np.int8); pnl = np.empty(cap); rsn = np.empty(cap, np.int8)
    k = 0
    i = 0
    next_ok = 0
    cur_day = -1; day_trades = 0; day_pnl = 0.0
    while i < n:
        if day_id[i] != cur_day:
            cur_day = day_id[i]; day_trades = 0; day_pnl = 0.0
        s = sig[i]
        if (s == 0 or t[i] < next_ok or not hour_ok[utc_hour[i]] or (ask[i] - bid[i]) > max_spread
                or day_trades >= max_trades_day or (daily_loss_px > 0 and day_pnl <= -daily_loss_px)):
            i += 1
            continue
        if s > 0:
            entry = ask[i] + slip
            tpl = entry + tp; sll = entry - sl
        else:
            entry = bid[i] - slip
            tpl = entry - tp; sll = entry + sl
        tend = t[i] + timeout_ms
        j = i + 1
        reason = 3
        exitp = 0.0
        while j < n:
            if day_id[j] != cur_day and False:
                pass
            if s > 0:
                b = bid[j]
                if b >= tpl:
                    exitp = tpl; reason = 1; break
                if b <= sll:
                    exitp = b - slip; reason = 2; break
                if t[j] >= tend or (t[j] - t[j - 1]) > 1800000:
                    exitp = b - slip; reason = 3; break
            else:
                a = ask[j]
                if a <= tpl:
                    exitp = tpl; reason = 1; break
                if a >= sll:
                    exitp = a + slip; reason = 2; break
                if t[j] >= tend or (t[j] - t[j - 1]) > 1800000:
                    exitp = a + slip; reason = 3; break
            j += 1
        if j >= n:
            break
        p = (exitp - entry) if s > 0 else (entry - exitp)
        e_i[k] = i; x_i[k] = j; dirn[k] = s; pnl[k] = p; rsn[k] = reason
        k += 1
        day_trades += 1
        day_pnl += p
        next_ok = t[j] + cooldown_ms
        i = j + 1
    return e_i[:k], x_i[:k], dirn[:k], pnl[:k], rsn[:k]


# --------------------------------------------------------------------------- costs & stats
@dataclass
class Costs:
    lot: float = 0.01
    contract: float = 100.0          # oz per lot
    commission_rt: float = 7.0       # USD per 1.0 lot round-turn (typical ECN/raw account)
    slip: float = 0.02               # USD per oz on market fills
    eurusd: float = 1.16             # account in EUR
    extra_spread: float = 0.0        # stress test: add to every spread

    @property
    def usd_per_px(self):            # USD P/L per 1.00 price move
        return self.lot * self.contract

    def commission_usd(self):
        return self.commission_rt * self.lot

    def tp_for_net_eur(self, net_eur: float) -> float:
        """Price distance (exit-side) needed for `net_eur` profit after commission."""
        return (net_eur * self.eurusd + self.commission_usd()) / self.usd_per_px


def stats(pnl_px, costs: Costs, t_entry=None, days=None):
    if len(pnl_px) == 0:
        return dict(trades=0, net_eur=0.0, pf=0.0, winrate=0.0, exp_eur=0.0, maxdd_eur=0.0,
                    avg_win_eur=0.0, avg_loss_eur=0.0, trades_per_day=0.0)
    usd = pnl_px * costs.usd_per_px - costs.commission_usd()
    eur = usd / costs.eurusd
    eq = np.cumsum(eur)
    dd = np.max(np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:] - eq) if len(eq) else 0
    wins = eur[eur > 0]; losses = eur[eur <= 0]
    gp = wins.sum(); gl = -losses.sum()
    return dict(trades=int(len(eur)), net_eur=float(eur.sum()),
                pf=float(gp / gl) if gl > 0 else float("inf"),
                winrate=float(len(wins) / len(eur)), exp_eur=float(eur.mean()),
                maxdd_eur=float(dd), avg_win_eur=float(wins.mean()) if len(wins) else 0.0,
                avg_loss_eur=float(losses.mean()) if len(losses) else 0.0,
                trades_per_day=float(len(eur) / days) if days else 0.0)


@dataclass
class Market:
    t: np.ndarray
    bid: np.ndarray
    ask: np.ndarray
    days: list
    mid: np.ndarray = field(init=False)
    utc_hour: np.ndarray = field(init=False)
    day_id: np.ndarray = field(init=False)
    _cache: dict = field(default_factory=dict, init=False)

    def __post_init__(self):
        self.mid = 0.5 * (self.bid + self.ask)
        self.utc_hour = ((self.t // 3600000) % 24).astype(np.int64)
        self.day_id = (self.t // 86400000).astype(np.int64)

    def back(self, s):
        key = ("back", s)
        if key not in self._cache:
            self._cache[key] = idx_back(self.t, s)
        return self._cache[key]

    def ema(self, tau):
        key = ("ema", tau)
        if key not in self._cache:
            self._cache[key] = ema_time(self.t, self.mid, float(tau))
        return self._cache[key]

    def rng(self, s):
        key = ("rng", s)
        if key not in self._cache:
            self._cache[key] = rolling_range(self.t, self.mid, int(s * 1000))
        return self._cache[key]

    def slice(self, d0: str, d1: str) -> "Market":
        a = np.searchsorted(self.t, _day_ms(d0)); b = np.searchsorted(self.t, _day_ms(d1) + 86400000)
        return Market(self.t[a:b], self.bid[a:b], self.ask[a:b], [d for d in self.days if d0 <= d <= d1])


def _day_ms(d: str) -> int:
    import datetime as dt
    return int(dt.datetime.strptime(d, "%Y%m%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
