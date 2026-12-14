"""Causal SHORT-only backtest engine: data loading, signal generators, simulation.

Every generator walks bars in time order and, for an entry at bar i, only reads
arrays at indices <= i (closed bars). Pivots are only used after their right
side (w bars) has closed. 4h filters read the last 4h bar whose CLOSE time is
<= the signal bar's close time. `audit.py` re-checks this by truncation.

Long-side comparison rows reuse the exact same code on a price-mirrored series
(o,h,l,c) -> (-o,-l,-h,-c): a short on the mirror is a long on the original.
"""
import bisect
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
SYMBOLS = ["BTC", "ETH", "SOL", "AVAX", "LINK", "DOGE", "ADA", "XRP", "BNB", "LTC", "DOT"]
TF_MS = {"5m": 300_000, "15m": 900_000, "1h": 3_600_000, "4h": 14_400_000}
DAY_MS = 86_400_000
MAX_HOLD_DAYS = 10      # time-out exit at close after this many days
WASTED_DAYS = 5         # "boşuna stop" look-forward window from entry

# ---- pre-registered strategy constants (not tuned) -------------------------
SWEEP_W = 5
SWEEP_WICK_BODY = 0.40
SWEEP_RR = 2.0
FVG_GAP_ATR = 0.3       # frozen rule: ONLY gaps SMALLER than 0.3*ATR are taken (Görev 4 fix;
                        # Görev 1 had this inverted: it kept gaps >= 0.3*ATR)
FVG_EXPIRY = 24         # bars a mid-gap limit stays live (assumption)
FVG_STOP_ATR = 1.0
FVG_TGT_ATR = 3.0
FVG_LOOKBACK = 8
FIB_W = 3               # pivot half-width on 1h
FIB_MIN_DROP_ATR = 5.0  # "sert düşüş": top->swept low >= 5*ATR(1h)
FIB_MAX_DROP_BARS = 72  # top -> first wick within 72 1h bars
FIB_GAP_MIN, FIB_GAP_MAX = 4, 24   # 1h bars strictly between the two wicks
FIB_REBOUND_ATR = 1.0   # "belirgin tepki" between the wicks >= 1*ATR
FIB_EXPIRY = 120        # entries allowed up to 120 1h bars after the 2nd wick
FIB_WICK2_TOL = 0.0     # 0 = 2nd wick strictly below the 1st (the rule). Only gorev4's near-miss
                        # search sets this > 0 temporarily; never used for results.


# ---- data -------------------------------------------------------------------
def load(sym, iv, mirror=False):
    df = pd.read_csv(os.path.join(DATA, f"{sym}_{iv}.csv.gz"))
    d = {"t": df.t.values.astype(np.int64), "o": df.o.values.astype(float),
         "h": df.h.values.astype(float), "l": df.l.values.astype(float),
         "c": df.c.values.astype(float), "v": df.v.values.astype(float),
         "tf": TF_MS[iv], "sym": sym, "iv": iv}
    if mirror:
        d["o"], d["h"], d["l"], d["c"] = -d["o"], -d["l"], -d["h"], -d["c"]
    d["atr"] = atr(d["h"], d["l"], d["c"])
    d["ema50"] = pd.Series(d["c"]).ewm(span=50, adjust=False).mean().values.copy()
    d["ema50"][:49] = np.nan
    return d


def load_funding(sym):
    f = pd.read_csv(os.path.join(DATA, f"{sym}_funding.csv.gz"))
    t = f.t.values.astype(np.int64)
    return t, np.concatenate([[0.0], np.cumsum(f.rate.values)])


def atr(h, l, c, n=14):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    a = np.full(len(tr), np.nan)
    if len(tr) > n:
        a[n - 1] = tr[:n].mean()
        for i in range(n, len(tr)):
            a[i] = (a[i - 1] * (n - 1) + tr[i]) / n
    return a


def htf_bear_mask(d, d4):
    """For each bar of d: was the last CLOSED 4h bar's close below its 4h EMA50?"""
    close_t = d["t"] + d["tf"]
    close4 = d4["t"] + d4["tf"]
    k = np.searchsorted(close4, close_t, side="right") - 1
    ok = k >= 0
    out = np.zeros(len(close_t), bool)
    kk = k[ok]
    out[ok] = d4["c"][kk] < d4["ema50"][kk]  # nan -> False
    return out


def pivots(h, l, w):
    """pivot high/low at j (strict left, >= right). Known only at bar j+w."""
    n = len(h)
    ph = np.zeros(n, bool)
    pl = np.zeros(n, bool)
    sh = pd.Series(h)
    sl = pd.Series(l)
    lmax = sh.shift(1).rolling(w).max().values
    rmax = sh[::-1].shift(1).rolling(w).max().values[::-1]
    lmin = sl.shift(1).rolling(w).min().values
    rmin = sl[::-1].shift(1).rolling(w).min().values[::-1]
    ph = (h > lmax) & (h >= rmax)
    pl = (l < lmin) & (l <= rmin)
    return np.nan_to_num(ph).astype(bool), np.nan_to_num(pl).astype(bool)


# ---- signal generators ------------------------------------------------------
# A signal: dict(i=entry bar, limit=bool (filled intrabar at bar i) else entry at
# close of bar i, E, S0 (strategy stop), T0 (strategy target), atr, meta...)

def gen_sweep(d, bear4h=None):
    h, l, o, c, a = d["h"], d["l"], d["o"], d["c"], d["atr"]
    n = len(h)
    ph, _ = pivots(h, l, SWEEP_W)
    levels = []  # sorted ascending, active (untouched) confirmed swing highs
    sigs = []
    for i in range(n):
        j = i - SWEEP_W - 1          # pivot at j confirmed at close of j+w = i-1
        if j >= 0 and ph[j]:
            bisect.insort(levels, h[j])
        if not levels:
            continue
        k = bisect.bisect_left(levels, h[i])   # levels[:k] < h[i] -> taken out now
        if k == 0:
            continue
        lvl = levels[k - 1]
        del levels[:k]
        if c[i] >= lvl:
            continue
        body = abs(c[i] - o[i])
        wick = h[i] - max(o[i], c[i])
        if not wick > SWEEP_WICK_BODY * body:
            continue
        if not np.isfinite(a[i]) or h[i] <= c[i]:
            continue
        if bear4h is not None and not bear4h[i]:
            continue
        E, S = c[i], h[i]
        sigs.append(dict(i=i, limit=False, E=E, S0=S, T0=E - SWEEP_RR * (S - E), atr=a[i]))
    return sigs


def gen_fvg(d, bear4h, gap_rule="lt"):
    """gap_rule='lt' (correct): gap < 0.3*ATR.  'ge' reproduces the inverted Görev 1 run."""
    h, l, o, c, a, e = d["h"], d["l"], d["o"], d["c"], d["atr"], d["ema50"]
    n = len(h)
    pending = []  # (k, mid, top, expiry)
    sigs = []
    for i in range(2, n):
        # 1) fills of gaps formed on earlier bars (order resting since close of k)
        keep = []
        for (k, mid, top) in pending:
            if i > k + FVG_EXPIRY:
                continue
            if h[i] >= mid:
                E = max(mid, o[i])
                lo8, hi8 = l[i - FVG_LOOKBACK:i].min(), h[i - FVG_LOOKBACK:i].max()
                q = (E - lo8) / (hi8 - lo8) if hi8 > lo8 else np.nan
                sigs.append(dict(i=i, limit=True, E=E, S0=E + FVG_STOP_ATR * a[k],
                                 T0=E - FVG_TGT_ATR * a[k], atr=a[k], quality=q, setup_t=d["t"][k]))
            else:
                keep.append((k, mid, top))
        pending = keep
        # 2) new bearish FVG completed at bar i (candles i-2, i-1, i)
        top, bot = l[i - 2], h[i]
        gap_ok = ((top - bot) < FVG_GAP_ATR * a[i]) if gap_rule == "lt" else ((top - bot) >= FVG_GAP_ATR * a[i])
        if top > bot and np.isfinite(a[i]) and gap_ok:
            if c[i] < e[i] and bear4h[i]:
                pending.append((i, (top + bot) / 2, top))
    return sigs


def gen_fib(d):
    """ZEN-type: sharp drop -> double-bottom sweep -> reaction into fib zone -> short.
    Returns signals for entry types A, B, C."""
    h, l, o, c, a = d["h"], d["l"], d["o"], d["c"], d["atr"]
    n = len(h)
    w = FIB_W
    ph, pl = pivots(h, l, w)
    ph_idx = np.flatnonzero(ph)
    pl_idx = np.flatnonzero(pl)
    sigs = []
    for b in pl_idx:
        s = b + w                    # arming bar: 2nd wick confirmed at close of s
        if s + 1 >= n or not np.isfinite(a[b]):
            continue
        # first wick a1: earlier pivot low, 4..24 bars between, strictly higher low
        cands = pl_idx[(pl_idx < b) & (b - pl_idx - 1 >= FIB_GAP_MIN) & (b - pl_idx - 1 <= FIB_GAP_MAX)]
        setup = None
        for a1 in cands[::-1]:
            if not l[b] < l[a1] * (1 + FIB_WICK2_TOL):
                continue
            if l[a1 + 1:b].min() < l[a1]:
                continue
            if h[a1 + 1:b].max() - l[a1] < FIB_REBOUND_ATR * a[b]:
                continue
            tops = ph_idx[ph_idx < a1]
            if len(tops) == 0:
                continue
            ht = tops[-1]            # nearest turning top before the first wick
            if a1 - ht > FIB_MAX_DROP_BARS:
                continue
            if l[ht:a1 + 1].min() < l[a1]:
                continue
            H, L = h[ht], l[b]
            if H - L < FIB_MIN_DROP_ATR * a[b]:
                continue
            setup = (a1, ht, H, L)
            break
        if setup is None:
            continue
        a1, ht, H, L = setup
        D = H - L
        lv = {x: L + x * D for x in (0.382, 0.5, 0.886)}
        meta = dict(setup_t=int(d["t"][b]), top_t=int(d["t"][ht]), H=H, L=L, a1=int(a1), b=int(b), ht=int(ht))
        done = {"A": False, "B": False, "C": False}
        touched = False      # reached >= 0.5 level
        broke382 = False     # a close below 0.382 after the zone touch
        star = False         # a reaction pivot high has been swept (wick above, close below)
        rtop = -np.inf       # reaction top so far
        last_rp = None       # most recent confirmed reaction pivot high (in zone)
        end = min(n, b + FIB_EXPIRY + 1)
        for i in range(b + 1, end):
            # --- state BEFORE bar i closes is known; entries at bar i use bar i data
            if i > s:
                live = True
                # Fib A: resting sell limit at 0.5 (placed at close of arming bar s)
                if not done["A"] and h[i] >= lv[0.5]:
                    E = max(lv[0.5], o[i])
                    if E < lv[0.886]:
                        sigs.append(dict(i=i, limit=True, E=E, S0=lv[0.886], T0=L, atr=a[i - 1],
                                         kind="A", star=star, **meta))
                    done["A"] = True
                # Fib B: sweep of the reaction pivot high, close back below
                if not done["B"] and last_rp is not None and h[i] > last_rp and c[i] < last_rp \
                        and h[i] < H and l[i] >= L:
                    sigs.append(dict(i=i, limit=False, E=c[i], S0=h[i], T0=L, atr=a[i],
                                     kind="B", star=True, **meta))
                    done["B"] = True
                # Fib C: after a close below 0.382, retest of 0.382 with a red close
                if not done["C"] and broke382 and h[i] >= lv[0.382] and c[i] < o[i] \
                        and l[i] >= L and h[i] < H:
                    S = max(rtop, h[i])
                    if S > c[i]:
                        sigs.append(dict(i=i, limit=False, E=c[i], S0=S, T0=L, atr=a[i],
                                         kind="C", star=star, **meta))
                    done["C"] = True
            # --- update state with bar i (after any entry at bar i)
            if l[i] < L or h[i] >= H:
                break                # new low below the swept dip / full retrace: setup dead
            if last_rp is not None and h[i] > last_rp and c[i] < last_rp:
                star = True
            rtop = max(rtop, h[i])
            if h[i] >= lv[0.5]:
                touched = True
            if touched and c[i] < lv[0.382]:
                broke382 = True
            p = i - w                # pivot high at p confirmed now (close of i)
            if p > b and ph[p] and h[p] >= lv[0.5] and h[p] < H:
                last_rp = h[p]
            if all(done.values()):
                break
    return sigs


# ---- simulation -------------------------------------------------------------
def simulate(d, sig, S, T, fund, fsign):
    """Short from sig['E'] with stop S > E and target T < E.
    Close entries start at bar i+1; limit fills start at the fill bar i where
    only the stop can trigger (intrabar order unknown => conservative).
    Same bar stop+target => stop. Returns dict or None if not enough data."""
    h, l, o, c, t, tf = d["h"], d["l"], d["o"], d["c"], d["t"], d["tf"]
    i, E = sig["i"], sig["E"]
    H = MAX_HOLD_DAYS * DAY_MS // tf
    W5 = WASTED_DAYS * DAY_MS // tf
    start = i if sig["limit"] else i + 1
    end = start + H
    if end > len(h):
        return None
    hs = h[start:end]
    ls = l[start:end].copy()
    if sig["limit"]:
        ls[0] = np.inf
    risk = S - E
    sh = hs >= S
    th = ls <= T
    si = int(np.argmax(sh)) if sh.any() else H
    ti = int(np.argmax(th)) if th.any() else H
    if si <= ti and si < H:
        x, outcome = si, "stop"
        px = S if (sig["limit"] and x == 0) else max(S, o[start + x])
    elif ti < H:
        x, outcome = ti, "target"
        px = T
    else:
        x, outcome = H - 1, "timeout"
        px = c[start + H - 1]
    R = (E - px) / risk
    mae = hs[:x + 1].max() - E
    mfe = E - min(E, ls[:x + 1].min())
    # unconstrained (ignore stop): does price reach T within 5 days?
    tw = th[:W5]
    reach = bool(tw.any())
    mae_unc = hs[:int(np.argmax(tw)) + 1].max() - E if reach else np.nan
    wasted = outcome == "stop" and reach
    t_in = t[i] + (tf if not sig["limit"] else 0)   # entry timestamp
    t_out = t[start + x] + tf
    ft, cum = fund
    f = cum[np.searchsorted(ft, t_out, side="right")] - cum[np.searchsorted(ft, t_in, side="right")]
    stop_pct = risk / abs(E)
    return dict(outcome=outcome, R_gross=R, rr=(E - T) / risk, stop_pct=stop_pct,
                funding_R=fsign * f / stop_pct, hold_h=(t_out - t_in) / 3_600_000,
                mae_atr=mae / sig["atr"], mae_R=mae / risk, mfe_R=mfe / risk,
                mae_unc_atr=mae_unc / sig["atr"], reach5d=reach, wasted=wasted,
                entry_time=int(t_in), exit_time=int(t_out))


# ---- Görev 2: trend filter for shorts (thresholds frozen BEFORE looking at results) ----
TREND_ER_N = 20          # Kaufman efficiency ratio window (4h bars)
TREND_ER_MIN = 0.30
TREND_RANGE_N = 20       # 4h bars for the high-low range
TREND_RANGE_ATR = 6.0    # range >= 6 * ATR(14, 4h)
TREND_SLOPE_N = 10       # EMA50(4h) now < EMA50(4h) 10 bars ago


def trend4h_ok(d4):
    """Per 4h bar k (evaluated at its close): conditions 1, 2 and 4 of the filter."""
    c, h, l = d4["c"], d4["h"], d4["l"]
    e50 = d4["ema50"]
    e200 = pd.Series(c).ewm(span=200, adjust=False).mean().values.copy()
    e200[:199] = np.nan
    n = TREND_ER_N
    change = np.abs(c - np.r_[np.full(n, np.nan), c[:-n]])
    vol = pd.Series(np.abs(np.diff(c, prepend=np.nan))).rolling(n).sum().values
    er = change / vol
    rng = pd.Series(h).rolling(TREND_RANGE_N).max().values - pd.Series(l).rolling(TREND_RANGE_N).min().values
    slope_ok = e50 < np.r_[np.full(TREND_SLOPE_N, np.nan), e50[:-TREND_SLOPE_N]]
    with np.errstate(invalid="ignore"):
        ok = (c < e50) & (e50 < e200) & slope_ok & (er >= TREND_ER_MIN) & (rng >= TREND_RANGE_ATR * d4["atr"])
    return np.nan_to_num(ok).astype(bool), dict(e200=e200, er=er, rng=rng)


def trend_short(d1, d4, ok4, i, limit):
    """Trend-short filter at a 1h signal. Close entry at bar i: uses 1h bar i and the
    last 4h bar closed by bar i's close. Limit fill inside bar i: bar i is not closed,
    so uses 1h bar i-1 and the last 4h bar closed by bar i's OPEN."""
    j = i - 1 if limit else i
    T = d1["t"][i] if limit else d1["t"][i] + d1["tf"]
    k = np.searchsorted(d4["t"] + d4["tf"], T, side="right") - 1
    if k < 0 or j < 0:
        return False
    return bool(ok4[k] and d1["c"][j] < d1["ema50"][j])
