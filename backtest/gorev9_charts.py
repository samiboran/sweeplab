"""Görev 9 grafikleri: vaka/LIT_1h.png, vaka/BTC_1h.png (tüm dönem) ve vaka/islem_<no>.png (15m yakın plan).
Giriş zamanı = son dokunuş tahmini (gorev9.py); kesik gri çizgi = en erken olası giriş."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "vaka")
D = os.path.join(HERE, "data", "vaka")


def kl(sym, iv):
    d = pd.read_csv(os.path.join(D, f"{sym}USDT_{iv}.csv.gz"))
    d["dt"] = pd.to_datetime(d.t, unit="ms")
    for n in (20, 50, 200):
        d[f"e{n}"] = d.c.ewm(span=n, adjust=False).mean()
    return d


def candles(ax, d, w):
    up = d.c >= d.o
    for m, col in ((up, "#26a69a"), (~up, "#ef5350")):
        x = d[m]
        ax.vlines(x.dt, x.l, x.h, color=col, lw=0.6, zorder=3)
        ax.bar(x.dt, (x.c - x.o).abs().clip(lower=x.c * 1e-5), bottom=np.minimum(x.o, x.c), width=w, color=col, zorder=3)


F = pd.read_csv(os.path.join(OUT, "islemler_baglam.csv"), parse_dates=["cikis_utc", "giris_utc", "giris_utc_ilk"])
F = F[F.ticker.isin(["LIT", "BTC"])]

for sym in ("LIT", "BTC"):
    d = kl(sym, "1h")
    d = d[d.dt >= "2026-09-25"]
    fig, ax = plt.subplots(figsize=(22, 8))
    ax.plot(d.dt, d.c, color="#555", lw=0.8, label="kapanış 1h")
    for n, c in ((20, "#1f77b4"), (50, "#ff7f0e"), (200, "#9467bd")):
        ax.plot(d.dt, d[f"e{n}"], color=c, lw=0.9, label=f"EMA{n}")
    for _, x in F[(F.ticker == sym)].iterrows():
        col = "#2e7d32" if x.yon == "LONG" else "#c62828"
        mk = "^" if x.yon == "LONG" else "v"
        osl = x.hesap == "Oslo"
        if pd.notna(x.giris_utc):
            ax.scatter(x.giris_utc, x.giris, marker="s" if osl else mk, s=70, color=col, edgecolor="k", zorder=5)
            ax.annotate("", xy=(x.cikis_utc, x.cikis), xytext=(x.giris_utc, x.giris),
                        arrowprops=dict(arrowstyle="->", color=col, lw=1.4, ls="--" if osl else "-"), zorder=5)
        if pd.notna(x.cikis_utc) and x.cikis_5m_icinde is True:
            ax.scatter(x.cikis_utc, x.cikis, marker="x", s=60, color=col, zorder=5)
        if pd.notna(x.cikis_utc) and x.cikis_5m_icinde is True:
            ax.text(x.cikis_utc, x.cikis, f" {x.no}", fontsize=8, color=col, zorder=6)
    ax.set_title(f"{sym}USDT perp (Binance) 1h — Efe: ▲ long / ▼ short, ok giriş→çıkış; "
                 + ("Oslo Bot: kare + kesik ok; " if sym == "BTC" else "") + "× çıkış. Giriş zamanı = son dokunuş tahmini")
    ax.legend(loc="upper right")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"{sym}_1h.png"), dpi=90)
    plt.close(fig)

K = {s: kl(s, "15m") for s in ("LIT", "BTC")}
for _, x in F[F.giris_utc.notna()].iterrows():
    d = K[x.ticker]
    i0 = d.dt.searchsorted(x.giris_utc) - 48
    i1 = d.dt.searchsorted(x.cikis_utc) + 24
    w = d.iloc[max(i0, 0):i1]
    if len(w) > 600:                     # very long holds: thin to keep the chart readable
        w = d.iloc[max(i0, 0):i1]
    fig, ax = plt.subplots(figsize=(14, 6))
    candles(ax, w, pd.Timedelta(minutes=10))
    ax.plot(w.dt, w.e20, color="#1f77b4", lw=0.9, label="EMA20 (15m)")
    ax.plot(w.dt, w.e50, color="#ff7f0e", lw=0.9, label="EMA50 (15m)")
    col = "#2e7d32" if x.yon == "LONG" else "#c62828"
    ax.axhline(x.giris, color=col, lw=0.8, ls=":", label=f"giriş {x.giris}")
    ax.axhline(x.cikis, color="k", lw=0.8, ls=":", label=f"çıkış {x.cikis}")
    ax.axvline(x.giris_utc, color=col, lw=1.2, label="giriş (son dokunuş)")
    if x.giris_utc_ilk >= w.dt.iloc[0]:
        ax.axvline(x.giris_utc_ilk, color="grey", lw=1.0, ls="--", label="en erken olası giriş")
    ax.axvline(x.cikis_utc, color="k", lw=1.2, label="çıkış")
    ax.set_title(f"#{x.no} {x.hesap} {x.ticker} {x.yon}  kaldıraç≈{x.kaldirac:.1f}x  hareket {x.hareket_pct:+.2f}%  "
                 f"PnL {x.pnl_usd:+.0f}$ ({x.pnl_pct:+.1f}%)  tutma {x.tutma_saat:.1f}–{x.tutma_saat_ilk:.1f} sa  (15m, UTC)")
    ax.legend(loc="best", fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"islem_{x.no}.png"), dpi=80)
    plt.close(fig)
print("ok")
