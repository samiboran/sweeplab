"""Görev 10 adım 0: Görev 9 bağlam analizi, OKX'in gerçek açılış/kapanış saatleriyle.

Kaynak: vaka/okx/efe_api_2026-12-14.json. Bu, herkese açık sayfanın veri adresinin (https://www.winningcircle.io/api/efe-yolda/okx)
2026-12-14 tarihli tek okumasıdır; efe-b görevi tarafından GitHub Actions'tan alındı, efe-kayit dalında. vaka/okx/efe_islemler_okx.csv
bundan üretildi. history[].id = "<hesap>:<posId>:<açılış ms>:<kapanış ms>" (UTC). Elle girilen Lighter kayıtlarında açılış yok -> ayrı.
avgPx bir POZİSYON ortalamasıdır (sonradan eklemeler dahil). Bağlam, açılış anındaki piyasa fiyatıyla (açılışı içeren 5m mumun
açılışı) hesaplanır; avgPx ile fark ayrıca raporlanır.
Çıktılar: vaka/okx/*.csv
"""
import os

import numpy as np
import pandas as pd

import efe as EF
import gorev9 as G9

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "vaka", "okx")
H = 3_600_000


def mae_mfe(sym, t0, t1, E, side):
    d = G9.DATA[sym]["5m"]
    a = np.searchsorted(d["t"], t0, "right") - 1
    b = np.searchsorted(d["t"], t1, "right") - 1
    hi, lo = d["h"][a:b + 1].max(), d["l"][a:b + 1].min()
    atr = G9.DATA[sym]["1h"]["atr"][G9.closed(G9.DATA[sym]["1h"], t0)]
    adv = (hi - E) if side < 0 else (E - lo)
    fav = (E - lo) if side < 0 else (hi - E)
    return dict(mae_pct=max(adv, 0) / E * 100, mae_atr=max(adv, 0) / atr, mfe_pct=max(fav, 0) / E * 100, mfe_atr=max(fav, 0) / atr,
                en_kotu_fiyat=hi if side < 0 else lo)


def rule_hits(sym):
    """Görev 10 K1/K2 signal bars on this coin (Binance 1h, data/vaka), as entry times (close of the signal bar)"""
    df = pd.read_csv(os.path.join(HERE, "data", "vaka", f"{sym}USDT_1h.csv.gz"))
    X = EF.coin_hours({k: df[k].values for k in "tohlc"})
    return X["t"][X["k1"]] + H, X["t"][X["k2"]] + H


def main():
    T = pd.read_csv(os.path.join(OUT, "efe_islemler_okx.csv"), parse_dates=["acilis_utc", "kapanis_utc"])
    S = T[T.inst.isin(["LIT", "BTC"]) & T.acilis_utc.notna()].copy()
    hits = {s: rule_hits(s) for s in ("LIT", "BTC")}
    rows = []
    for _, x in S.iterrows():
        sym, side = x.inst, (-1 if x.yon == "SHORT" else 1)
        t0, t1 = int(x.acilis_utc.value // 10**6), int(x.kapanis_utc.value // 10**6)
        d5 = G9.DATA[sym]["5m"]
        j = np.searchsorted(d5["t"], t0, "right") - 1
        P = d5["o"][j]
        r = dict(x.to_dict(), piyasa_acilis=P, ort_fark_pct=(x.giris / P - 1) * 100, tutma_saat=(t1 - t0) / H,
                 hareket_pct=side * (x.cikis / x.giris - 1) * 100)
        r.update(mae_mfe(sym, t0, t1, x.giris, side))
        r["mae_marj_pct"] = r["mae_pct"] * x.kaldirac
        real = side * (x.cikis - x.giris)
        fav = r["mfe_pct"] / 100 * x.giris
        r["alinan_mfe"] = real / fav if fav > 0 else np.nan
        r.update(G9.feats(sym, t0, P))
        k1t, k2t = hits[sym]
        same = k1t if side < 0 else k2t
        r["kural_3s_icinde"] = bool(((same <= t0) & (same > t0 - 3 * H)).any())     # signal in the 3h before the open
        r["kural_24s_icinde"] = bool(((same <= t0) & (same > t0 - 24 * H)).any())
        rows.append(r)
    F = pd.DataFrame(rows)
    F.to_csv(os.path.join(OUT, "okx_baglam.csv"), index=False)

    R = pd.read_csv(os.path.join(HERE, "vaka", "rastgele_baglam.csv.gz"))
    num = ["1h_ema50_uzak_atr", "1h_ema200_uzak_atr", "4h_ema50_uzak_atr", "4h_ema200_uzak_atr", "4h_ema50_egim_atr",
           "aralik8", "aralik24", "aralik96", "rsi15", "rsi1h", "getiri_4s", "getiri_24s", "hacim_orani", "btc_getiri_4s",
           "swing_h_uzak_atr", "swing_l_uzak_atr"]
    boo = ["1h_ema50_ust", "4h_ema50_ust", "4h_ema200_ust", "fvg1h_ayi", "fvg1h_boga", "sweep_yukari", "sweep_asagi",
           "trend_filtresi_short"]
    eff = []
    for name, g in (("LIT SHORT", F[(F.inst == "LIT") & (F.yon == "SHORT")]), ("LIT LONG", F[(F.inst == "LIT") & (F.yon == "LONG")]),
                    ("BTC manuel", F[(F.inst == "BTC") & (F.hesap == "manual")]), ("BTC bot", F[(F.inst == "BTC") & (F.hesap == "bot")])):
        rr = R[R.ticker == name.split()[0]]
        for c in num:
            x, y = g[c].dropna().values, rr[c].dropna().values
            auc = ((x[:, None] > y[None, :]).mean() + 0.5 * (x[:, None] == y[None, :]).mean()) if len(x) else np.nan
            eff.append(dict(grup=name, n=len(x), ozellik=c, efe_medyan=np.median(x) if len(x) else np.nan,
                            rastgele_medyan=np.median(y), auc=auc))
        for c in boo:
            x, y = g[c].astype(float), rr[c].astype(float)
            eff.append(dict(grup=name, n=len(x), ozellik=c, efe_oran=x.mean(), rastgele_oran=y.mean(), fark_puan=(x.mean() - y.mean()) * 100))
    pd.DataFrame(eff).to_csv(os.path.join(OUT, "okx_rastgele_karsilastirma.csv"), index=False)

    # Görev 9 taslak kuralları (rapor9 §5), gerçek açılış anında
    k1 = F["1h_ema50_ust"].astype(bool) & (F.aralik24 >= 0.5)
    k2 = (F["1h_ema20_uzak_atr"] < 0) & (F.getiri_24s < -3)
    tas = []
    for name, m, yon in (("taslak K1 (short)", k1, "SHORT"), ("taslak K2 (long)", k2, "LONG")):
        for sym in ("LIT", "BTC"):
            g = (F.inst == sym) & (F.yon == yon) & (F.hesap == "manual")
            tas.append(dict(kural=name, coin=sym, n=int(g.sum()), uyan=int((m & g).sum())))
    pd.DataFrame(tas).to_csv(os.path.join(OUT, "okx_taslak_kurallar.csv"), index=False)
    print(F[["hesap", "inst", "yon", "acilis_utc", "kaldirac", "giris", "piyasa_acilis", "ort_fark_pct", "tutma_saat", "hareket_pct",
             "mae_pct", "mae_marj_pct", "mfe_pct", "alinan_mfe", "1h_ema50_ust", "aralik24", "getiri_24s", "rsi1h",
             "kural_3s_icinde", "kural_24s_icinde"]].round(2).to_string())
    print(pd.DataFrame(tas))


if __name__ == "__main__":
    main()
