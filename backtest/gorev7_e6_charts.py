"""Görev 7 E6 visual check: 10 random signals from the slowest decline quartile (Q1) and 5 from the sharpest (Q4),
filtered E6 signals (= E4 setup + 4h/1h short filter), quartile edges frozen in results/gorev7_e6_sinirlar.json.
Charts end at the last CLOSED bar before the limit fill (the fill bar is the "giriş mumu" placeholder), prices in bp
from the entry price, no coin/date/outcome; the quartile is shown only after the user's decision.
Avoids the blind set (±48h same coin) and the Görev 7 DIP charts (±48h same coin).
Outputs kontrol/ydip_grafikler.json, kontrol/ydip_sayisal.json, private identity file (hash in kontrol/ydip_kimlik.sha256),
review PNGs in $REVIEW_DIR (default /tmp/gorev7_e6_review)."""
import hashlib
import json
import os

import numpy as np
import pandas as pd

import engine as E
import gorev7 as G
import gorev7_e6 as E6
import gorev7_charts as GC
import ozel

KDIR = os.path.join(E.HERE, "kontrol")
SEED = 7575
PRE = 70


def chart(d, d4, s, sid):
    p, sh, b, k = s["p"], s["sh"], s["b"], s["k"]
    e = k - 1                                   # last closed bar before the fill
    a0 = max(0, min(sh - 3, e - PRE))
    sl = slice(a0, e + 1)
    E0 = s["E"]
    mid, up, lo = G.bb(d["c"])
    k4 = int(np.searchsorted(d4["t"] + d4["tf"], d["t"][e] + d["tf"], side="right"))
    s4 = slice(max(0, k4 - 40), k4)
    r = [x for x in range(b, b + G.RECLAIM + 1) if d["c"][x] > d["l"][p]][0]
    wb = b + int(np.argmin(d["l"][b:r + 1]))
    top, bot, x = s["fvg"]
    n = GC.norm
    return dict(id=sid, typ="YDIP", o=n(d["o"][sl], E0), h=n(d["h"][sl], E0), l=n(d["l"][sl], E0), c=n(d["c"][sl], E0),
                e50=n(d["ema50"][sl], E0), bbm=n(mid[sl], E0), bbu=n(up[sl], E0), bbl=n(lo[sl], E0),
                o4=n(d4["o"][s4], E0), h4=n(d4["h"][s4], E0), l4=n(d4["l"][s4], E0), c4=n(d4["c"][s4], E0), e504=n(d4["ema50"][s4], E0),
                marks=[dict(x=sh - a0, t="tepe"), dict(x=p - a0, t="1. dip"), dict(x=wb - a0, t="2. iğne")],
                stop=n([s["S2"]], E0)[0], tp=n([E0 - 2 * (s["S2"] - E0)], E0)[0],
                lines2=[dict(v=n([s["S3"]], E0)[0], col="#ff8f6b", t="yapısal stop (3R)"), dict(v=n([E0 - 3 * (s["S3"] - E0)], E0)[0], col="#7fd1ae", t="3R hedef")],
                box=dict(x0=max(x - a0, 0), x1=e - a0, top=n([top], E0)[0], bot=n([bot], E0)[0]),
                atr=round(s["atr"] / E0 * 10000, 1), inline=True)


def scan_full(d, d4):
    """E6 signals with the FVG tuple kept (scan_e6 does not return it)."""
    out = []
    for s in E6.scan_e6(d, d4):
        ph, _ = E.pivots(d["h"], d["l"], G.W_PIV)
        r = [x for x in range(s["b"], s["b"] + G.RECLAIM + 1) if d["c"][x] > d["l"][s["p"]]][0]
        s["fvg"] = G.find_fvg(d, s["sh"], s["p"], r)
        s["r"] = r
        out.append(s)
    return out


def numeric(d, s, q, edges):
    h, l, c, o, a = d["h"], d["l"], d["c"], d["o"], d["atr"]
    p, sh, b, k, r = s["p"], s["sh"], s["b"], s["k"], s["r"]
    W = l[b:r + 1].min()
    top, bot, x = s["fvg"]
    return {
        "1": (bool(l[p] < l[p - 5:p].min() and l[p] <= l[p + 1:p + 6].min()), "1. dip: fractal w=5"),
        "2": (bool(4 <= b - p <= 24 and l[b] < l[p]), f"2. iğne 1. dipten {b-p} mum sonra, {(l[p]-W)/a[b]:.2f}×ATR altında"),
        "3": (bool(r - b <= 2 and c[r] > l[p]), f"geri alım iğneden {r-b} mum sonra"),
        "4": (bool(bool(h[x + 3:r + 1].max(initial=-np.inf) < top) and top - bot >= G.FVG_MIN * a[x + 2]),
              f"FVG dolmamış, boşluk {(top-bot)/a[x+2]:.2f}×ATR"),
        "5": (bool(r < k <= b + G.REACT and h[k] >= bot and h[r + 1:k].max(initial=-np.inf) < bot),
              f"FVG'ye ilk dokunuş 2. iğneden {k-b} mum sonra"),
        "6": (bool(l[b + 1:k + 1].min() >= W), "dokunuşa kadar 2. iğnenin altına inilmedi"),
        "7": (bool(s["ok"]), "4h + 1h short filtresi (k−1 kapanışında)"),
        "8": (True, f"düşüş hızı {s['hiz']:.3f} ATR/mum ({s['dusus_mum']} mum) → Q{q} (sınırlar {', '.join(f'{v:.3f}' for v in edges)})"),
        "9": (True, f"en büyük tek mum gövdesi {s['en_buyuk']:.2f}×ATR"),
    }


def main():
    rng = np.random.default_rng(SEED)
    edges = json.load(open(os.path.join(E.HERE, "results", "gorev7_e6_sinirlar.json")))["sinirlar"]["hiz"]
    blind = ozel.read_key()
    bl = {}
    for _, x in blind.iterrows():
        bl.setdefault(x.coin, []).append(int(x.giris_zamani) if str(x.giris_zamani).isdigit() else int(pd.Timestamp(x.giris_zamani).value // 10**6))
    dk = pd.read_csv(os.path.join(os.path.dirname(ozel.KEY), "gorev7_kimlik.csv"))
    for _, x in dk.iterrows():
        bl.setdefault(x.coin, []).append(int(x.t))
    clash = lambda sym, t: any(abs(t - u) <= 48 * 3_600_000 for u in bl.get(sym, []))
    pools = {1: [], 4: []}
    cache = {}
    for sym in E.SYMBOLS:
        d, d4 = E.load(sym, "1h"), E.load(sym, "4h")
        cache[sym] = (d, d4)
        seen = set()
        for s in scan_full(d, d4):
            if not s["ok"] or s["k"] in seen or s["S2"] <= s["E"] or clash(sym, int(d["t"][s["k"]])):
                continue
            seen.add(s["k"])
            q = 1 + int(np.searchsorted(edges, s["hiz"], side="right"))
            if q in pools:
                pools[q].append((sym, s, q))
    pick = [pools[1][j] for j in rng.choice(len(pools[1]), 10, replace=False)] + [pools[4][j] for j in rng.choice(len(pools[4]), 5, replace=False)]
    order = rng.permutation(len(pick))
    ids, items, nums, kim = set(), [], {}, []
    for j in order:
        sym, s, q = pick[j]
        while True:
            sid = rng.bytes(5).hex()
            if sid not in ids:
                ids.add(sid)
                break
        d, d4 = cache[sym]
        ch = chart(d, d4, s, sid)
        ch["grup"] = "Yavaş dip (Q1, en yavaş çeyrek)" if q == 1 else "Sert dip (Q4, en sert çeyrek)"
        items.append(ch)
        nums[sid] = dict(grup=ch["grup"], neden="", sayisal={k: dict(ok=v[0], deger=v[1]) for k, v in numeric(d, s, q, edges).items()})
        kim.append(dict(id=sid, grup=ch["grup"], coin=sym, t=int(d["t"][s["k"]])))
    json.dump(items, open(os.path.join(KDIR, "ydip_grafikler.json"), "w"), separators=(",", ":"), default=lambda o: o.item())
    json.dump(nums, open(os.path.join(KDIR, "ydip_sayisal.json"), "w"), ensure_ascii=False, indent=1)
    path = os.path.join(os.path.dirname(ozel.KEY), "gorev7_e6_kimlik.csv")
    pd.DataFrame(kim).to_csv(path, index=False)
    open(os.path.join(KDIR, "ydip_kimlik.sha256"), "w").write(
        hashlib.sha256(open(path, "rb").read()).hexdigest() + "  gorev7_e6_kimlik.csv (private; regenerate: python3 gorev7_e6_charts.py)\n")
    os.environ.setdefault("REVIEW_DIR", "/tmp/gorev7_e6_review")
    for it in items:
        it.setdefault("giris", "E6")
        it.setdefault("extra", f"[{it['grup'][:6]}]")
    GC.render(items)
    print("pool Q1", len(pools[1]), "Q4", len(pools[4]))


if __name__ == "__main__":
    main()
