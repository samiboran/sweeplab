"""Keşif (test değil, p-değeri yok): "3x kaldıraç, 2R hedef, her işlem 100 $ teminat" senaryosu.

A) Efe'nin OKX işlemleri (LIT + BTC, manuel hesap), gerçek açılış saatinde piyasa fiyatından giriş, aynı yön.
   Efe'nin stopu bilinmediği için stop = K1/K2 yapısal stopu (son 24 kapanmış 1h mumun en yükseği x1.005 short /
   en düşüğü x0.995 long), hedef = 2 x stop mesafesi. Zaman aşımı yok: veri sonuna (2026-12-13) kadar 5m mumlarla,
   aynı mumda ikisi -> stop.
B) Görev 10 K1/K2 sinyalleri (2021-2026, aynı evren, LIT hariç), hedef -%2 yerine 2R; stop ve 24 saat zaman aşımı aynı.
Para: 100 $ teminat x 3 = 300 $ pozisyon; komisyon gidiş-dönüş %0,15 (pozisyon üzerinden), funding dahil.
"""
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import efe as EF

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "efe", "kesif_2r")
MARGIN, LEV, FEE, RR = 100.0, 3.0, 0.0015, 2.0
POS = MARGIN * LEV
H = EF.H


def efe_trades():
    import gorev9 as G9
    T = pd.read_csv(os.path.join(HERE, "vaka", "okx", "efe_islemler_okx.csv"), parse_dates=["acilis_utc"])
    T = T[T.inst.isin(["LIT", "BTC"]) & (T.hesap == "manual") & T.acilis_utc.notna()]
    rows = []
    for _, x in T.iterrows():
        side = -1 if x.yon == "SHORT" else 1
        d1, d5 = G9.DATA[x.inst]["1h"], G9.DATA[x.inst]["5m"]
        t0 = int(x.acilis_utc.value // 10**6)
        k = G9.closed(d1, t0)
        j = int(np.searchsorted(d5["t"], t0, "right"))         # first 5m bar starting after the open time
        E = d5["o"][j]                                         # market price just after the open (no averaging)
        S = (d1["h"][k - 23:k + 1].max() * 1.005) if side < 0 else (d1["l"][k - 23:k + 1].min() * 0.995)
        dist = abs(S - E)
        Tg = E + side * RR * dist
        res, px, te = "açık (veri bitti)", d5["c"][-1], d5["t"][-1]
        if (side < 0 and E >= S) or (side > 0 and E <= S):      # price already beyond the 24h stop level
            rows.append(dict(coin=x.inst, yon=x.yon, acilis=x.acilis_utc, giris=E, stop=S, hedef=np.nan, stop_pct=np.nan,
                             sonuc="geçersiz", kapanis=pd.NaT, pnl_usd=0.0, efe_pnl_pct=x.pnl_pct, efe_kaldirac=x.kaldirac))
            continue
        for q in range(j, len(d5["t"])):
            sh = d5["h"][q] >= S if side < 0 else d5["l"][q] <= S
            th = d5["l"][q] <= Tg if side < 0 else d5["h"][q] >= Tg
            if sh:
                gp = q > j and ((d5["o"][q] >= S) if side < 0 else (d5["o"][q] <= S))
                res, px, te = "stop", (d5["o"][q] if gp else S), d5["t"][q]
                break
            if th:
                res, px, te = "hedef", Tg, d5["t"][q]
                break
        r = side * (px - E) / E - FEE
        rows.append(dict(coin=x.inst, yon=x.yon, acilis=x.acilis_utc, giris=E, stop=S, hedef=Tg, stop_pct=dist / E * 100,
                         sonuc=res, kapanis=pd.to_datetime(te, unit="ms"), pnl_usd=POS * r,
                         efe_pnl_pct=x.pnl_pct, efe_kaldirac=x.kaldirac))
    return pd.DataFrame(rows)


def coin_2r(args):
    pair, udays = args
    d, fund = EF.load(pair)
    X = EF.coin_hours(d)
    t = X["t"]
    entry_t = np.r_[t[1:], np.int64(-1)]
    eday = entry_t // EF.DAY * EF.DAY
    lo, hi = pd.Timestamp(EF.START).value // 10**6, pd.Timestamp(EF.END_ENTRY).value // 10**6
    elig = np.isin(eday, udays) & (entry_t >= lo) & (entry_t <= hi) & X["win_ok"]
    out = []
    for name, sig, side in (("K1", X["k1"], -1), ("K2", X["k2"], 1)):
        js = np.flatnonzero(sig & elig)
        js = js[js + 1 < len(t)]
        if not len(js):
            continue
        E = X["o"][js + 1]
        S = X["hi24"][js] * EF.K1_STOP_MULT if side < 0 else X["lo24"][js] * EF.K2_STOP_MULT
        tgt = RR * np.abs(S - E) / E                         # 2R as a fraction of the entry price
        R = EF.simulate(X, fund, js, side, tgt)
        R = EF.one_position(R[R.valid].reset_index(drop=True))
        R["kural"], R["coin"] = name, pair
        out.append(R)
    return pd.concat(out, ignore_index=True) if out else None


def main():
    os.makedirs(OUT, exist_ok=True)
    A = efe_trades()
    A.to_csv(os.path.join(OUT, "efe_2r.csv"), index=False)
    U = pd.read_csv(os.path.join(HERE, "efe", "evren.csv.gz"))
    U = U[~U.coin.isin(EF.EXCLUDE)]
    with ProcessPoolExecutor(4) as ex:
        parts = [p for p in ex.map(coin_2r, [(c, g.day.values) for c, g in U.groupby("coin")], chunksize=4) if p is not None]
    B = pd.concat(parts, ignore_index=True)
    B["pnl_usd"] = POS * (B.gross + B.funding - FEE)
    B[["kural", "coin", "entry_t", "E", "S", "Tg", "cikis", "gross", "funding", "stop_dist", "pnl_usd"]].to_csv(
        os.path.join(OUT, "kural_2r.csv.gz"), index=False, compression="gzip")
    print(A.to_string())
    for name, g in [("Efe (LIT+BTC)", A)] + [(k, B[B.kural == k]) for k in ("K1", "K2")]:
        col = "sonuc" if "sonuc" in g else "cikis"
        print(name, len(g), g[col].value_counts().to_dict(), "toplam $", round(g.pnl_usd.sum(), 2),
              "ort $", round(g.pnl_usd.mean(), 2))
    B["yil"] = pd.to_datetime(B.entry_t, unit="ms").dt.year
    print(B.groupby(["kural", "yil"]).agg(n=("pnl_usd", "size"), hedef=("cikis", lambda s: (s == "hedef").sum()),
                                           stop=("cikis", lambda s: (s == "stop").sum()), toplam=("pnl_usd", "sum")).round(0))


if __name__ == "__main__":
    main()
