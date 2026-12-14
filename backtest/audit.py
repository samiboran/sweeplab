"""Look-ahead audit by truncation.

For a random sample of signals with entry bar i, rebuild the inputs using ONLY
data available at that moment and re-run the generator:
  * the signal timeframe is cut to bars [0..i]; indicators are recomputed;
  * for intrabar limit fills (FVG, Fib A) the fill bar's low/close are not
    known yet, so they are overwritten with garbage (l=c=o);
  * the 4h series is cut to bars that had opened by bar i's close, and a 4h bar
    that had NOT closed yet gets a garbage close (flips the EMA filter if used).
The signal at bar i must come out identical (same E, S0, T0, atr). Any
mismatch means the generator used information from after the signal.
"""
import sys

import numpy as np

import engine as E

N_SAMPLE = 25


def cut(d, i, garbage_bar=False):
    x = {k: (v[:i + 1].copy() if isinstance(v, np.ndarray) else v) for k, v in d.items()}
    if garbage_bar:
        x["l"][i] = x["o"][i]
        x["c"][i] = x["o"][i]
    x["atr"] = E.atr(x["h"], x["l"], x["c"])
    import pandas as pd
    x["ema50"] = pd.Series(x["c"]).ewm(span=50, adjust=False).mean().values.copy()
    x["ema50"][:49] = np.nan
    return x


def cut4h(d4, t_close):
    k = np.searchsorted(d4["t"], t_close, side="left")  # 4h bars opened before t_close
    x = {kk: (v[:k].copy() if isinstance(v, np.ndarray) else v) for kk, v in d4.items()}
    if k and x["t"][-1] + x["tf"] > t_close:      # still forming -> garbage close
        x["c"][-1] = x["c"][-1] * (100.0 if x["c"][-1] < x["ema50"][-1] else 0.01)
    import pandas as pd
    x["ema50"] = pd.Series(x["c"]).ewm(span=50, adjust=False).mean().values.copy()
    x["ema50"][:49] = np.nan
    return x


def same(a, b):
    return all(np.isclose(a[k], b[k], rtol=1e-9, equal_nan=True) for k in ("E", "S0", "T0", "atr"))


def check(name, d, d4, gen, rng):
    sigs = gen(d, d4)
    bad = 0
    pick = rng.choice(len(sigs), min(N_SAMPLE, len(sigs)), replace=False) if sigs else []
    for j in pick:
        s = sigs[j]
        i = s["i"]
        x = cut(d, i, garbage_bar=s["limit"])
        x4 = cut4h(d4, d["t"][i] + d["tf"]) if d4 is not None else None
        got = [g for g in gen(x, x4) if g["i"] == i and g.get("kind") == s.get("kind")]
        if not any(same(g, s) for g in got):
            bad += 1
            print("  MISMATCH", name, i, s, got[:2])
    print(f"{name}: {len(pick)} sampled signals re-derived from truncated data, mismatches={bad}")
    return bad


def check_trend(sym, rng):
    """Trend filter at Fib A fills must equal the value recomputed from truncated data."""
    d1, d4 = E.load(sym, "1h"), E.load(sym, "4h")
    ok4, _ = E.trend4h_ok(d4)
    sigs = [s for s in E.gen_fib(d1) if s["kind"] == "A"]
    pick = rng.choice(len(sigs), min(40, len(sigs)), replace=False)
    bad = 0
    for j in pick:
        s = sigs[j]
        i = s["i"]
        full = E.trend_short(d1, d4, ok4, i, True)
        x = cut(d1, i, garbage_bar=True)                 # fill bar: low/close unknown
        x["c"][i] = x["h"][i]                            # make bar i's close extreme too
        x4 = cut4h(d4, d1["t"][i])                       # 4h bars opened before the fill bar opened
        ok4x, _ = E.trend4h_ok(x4)
        if E.trend_short(x, x4, ok4x, i, True) != full:
            bad += 1
            print("  TREND MISMATCH", sym, i)
    print(f"{sym} trend filter: {len(pick)} Fib A fills re-derived from truncated data, mismatches={bad}")
    return bad


def main():
    rng = np.random.default_rng(7)
    syms = sys.argv[1:] or ["BTC", "SOL", "DOGE"]
    bad = 0
    for sym in syms:
        d4 = E.load(sym, "4h")
        d1 = E.load(sym, "1h")
        bad += check(f"{sym} Fib", d1, None, lambda d, _: E.gen_fib(d), rng)
        bad += check(f"{sym} FVG1h", d1, d4, lambda d, x4: E.gen_fvg(d, E.htf_bear_mask(d, x4)), rng)
        for tf in ["5m", "15m", "1h"]:
            d = E.load(sym, tf)
            bad += check(f"{sym} Sweep {tf}", d, d4, lambda d, _: E.gen_sweep(d), rng)
            bad += check(f"{sym} Sweep {tf} +4hEMA50", d, d4,
                         lambda d, x4: E.gen_sweep(d, E.htf_bear_mask(d, x4)), rng)
        bad += check_trend(sym, rng)
    print("TOTAL MISMATCHES:", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
