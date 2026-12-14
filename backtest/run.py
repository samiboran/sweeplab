"""Generate signals, simulate every stop/target variant + random controls.

Output: results/trades.csv.gz (every simulated trade, all variants, short + long
comparison), results/random.csv.gz (random-entry control trades).
"""
import multiprocessing as mp
import os
import sys

import numpy as np
import pandas as pd

import engine as E

OUT = os.path.join(E.HERE, "results")
STD_BUF = [("S0", 0.0), ("S1", 0.25), ("S2", 0.5), ("S3", 1.0)]
FVG_MULT = [("S0 1.0xATR", 1.0), ("S1 1.25xATR", 1.25), ("S2 1.5xATR", 1.5),
            ("S3 2.0xATR", 2.0), ("S4 2.5xATR", 2.5)]
RANDOM_K = 3
SEED = 12345


def configs():
    """(strategy, config, timeframe)"""
    cfg = [("Fib", "Fib", "1h"), ("FVG1h", "FVG1h", "1h")]
    for tf in ["5m", "15m", "1h"]:
        cfg += [("Sweep", f"Sweep {tf}", tf), ("Sweep", f"Sweep {tf} +4hEMA50", tf)]
    return cfg


def variants(strategy, sig):
    """yield (variant, target_mode, S, T)"""
    Ent, S0, T0, a = sig["E"], sig["S0"], sig["T0"], sig["atr"]
    if strategy == "FVG1h":
        for name, m in FVG_MULT:
            S = Ent + m * a
            yield name, "own", S, T0
            yield name, "3R", S, Ent - 3 * (S - Ent)
    else:
        for name, b in STD_BUF:
            S = S0 + b * a
            yield name, "own", S, T0
            yield name, "3R", S, Ent - 3 * (S - Ent)


def run_coin(sym):
    rng = np.random.default_rng(SEED + E.SYMBOLS.index(sym))
    fund = E.load_funding(sym)
    trades, rand = [], []
    cache = {}
    for mirror in (False, True):
        side = "long" if mirror else "short"
        fsign = -1.0 if mirror else 1.0
        for tf in ["5m", "15m", "1h", "4h"]:
            cache[(tf, mirror)] = E.load(sym, tf, mirror)
        d4 = cache[("4h", mirror)]
        for strategy, config, tf in configs():
            d = cache[(tf, mirror)]
            if strategy == "Fib":
                sigs = E.gen_fib(d)
            elif strategy == "FVG1h":
                sigs = E.gen_fvg(d, E.htf_bear_mask(d, d4))
            else:
                filt = E.htf_bear_mask(d, d4) if "EMA50" in config else None
                sigs = E.gen_sweep(d, filt)
            n = len(d["h"])
            H = E.MAX_HOLD_DAYS * E.DAY_MS // d["tf"]
            valid = np.flatnonzero(np.isfinite(d["atr"]) & (np.arange(n) + H + 1 < n))
            for sg in sigs:
                if not (sg["S0"] > sg["E"] > sg["T0"]) or not np.isfinite(sg["atr"]):
                    continue
                for var, tmode, S, T in variants(strategy, sg):
                    # long side: only the strategy's own stop/target, for one comparison row
                    if mirror and not (var.startswith("S0") and tmode == "own"):
                        continue
                    r = E.simulate(d, sg, S, T, fund, fsign)
                    if r is None:
                        continue
                    sign = -1 if mirror else 1
                    rec = dict(coin=sym, strategy=strategy, config=config + (" " + sg["kind"] if "kind" in sg else ""),
                               side=side, variant=var, target=tmode,
                               entry=sign * sg["E"], stop=sign * S, tp=sign * T, atr=sg["atr"],
                               star=sg.get("star", np.nan), quality=sg.get("quality", np.nan),
                               setup_time=sg.get("setup_t", np.nan), signal_bar_time=int(d["t"][sg["i"]]))
                    rec.update(r)
                    trades.append(rec)
                    # random control: same coin/timeframe, random bar, same ATR-relative distances
                    if mirror:
                        continue
                    ds, dt = (S - sg["E"]) / sg["atr"], (sg["E"] - T) / sg["atr"]
                    for k in rng.choice(valid, RANDOM_K):
                        e = d["c"][k]
                        rs = dict(i=int(k), limit=False, E=e, atr=d["atr"][k])
                        rr = E.simulate(d, rs, e + ds * rs["atr"], e - dt * rs["atr"], fund, 1.0)
                        if rr is None:
                            continue
                        rand.append(dict(coin=sym, config=rec["config"], variant=var, target=tmode,
                                         outcome=rr["outcome"], R_gross=rr["R_gross"], rr=rr["rr"],
                                         stop_pct=rr["stop_pct"], funding_R=rr["funding_R"],
                                         wasted=rr["wasted"], mae_unc_atr=rr["mae_unc_atr"],
                                         entry_time=rr["entry_time"]))
            print(sym, side, config, len(sigs), flush=True)
    return pd.DataFrame(trades), pd.DataFrame(rand)


def main():
    os.makedirs(OUT, exist_ok=True)
    syms = sys.argv[1:] or E.SYMBOLS
    with mp.Pool(4) as p:
        res = p.map(run_coin, syms)
    tr = pd.concat([r[0] for r in res], ignore_index=True)
    rd = pd.concat([r[1] for r in res], ignore_index=True)
    tr.to_csv(os.path.join(OUT, "trades.csv.gz"), index=False, compression="gzip")
    rd.to_csv(os.path.join(OUT, "random.csv.gz"), index=False, compression="gzip")
    print("trades", len(tr), "random", len(rd))


if __name__ == "__main__":
    main()
