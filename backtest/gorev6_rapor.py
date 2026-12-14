"""Görev 6 report (rapor6.md) and the 3 example-event charts (g6/ornek_olay_*.png)."""
import json
import os

import numpy as np
import pandas as pd
from scipy import stats

import gorev6 as G

G6 = G.G6
HERE = G.HERE
PRIOR = 223                  # Görev 1–4
A3_TESTS = 6                 # spike direction: 3 windows x 2 thresholds
B_TESTS = 4 * 4 * 8          # 4 cells x 4 exits x 8 p-values (4 groups vs 0, 4 comparisons)
N_ALL = PRIOR + A3_TESTS + B_TESTS
BONF = 0.05 / N_ALL


def pf(p):
    return "" if pd.isna(p) else ("<0.0001" if p < 1e-4 else f"{p:.4f}")


def grafik():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fr = json.load(open(os.path.join(G6, "takipciler.json")))
    pairs, D = G.load_all()
    btc = D["BTCUSDT"]
    ev, r = G.find_events(btc["c"], 60, 0.03, G.SPLIT, G.M - G.DAYM - 2)
    pick = sorted(ev, key=lambda i: r[i])[:3]          # rule: the 3 deepest N60/T3 triggers of the second half
    for n, i in enumerate(pick, 1):
        fig, ax = plt.subplots(figsize=(12, 5.5))
        x = np.arange(-90, 241)
        for p, col in [("BTCUSDT", "k")] + list(zip(fr["en_iyi_5"][:3], ["#d0453f", "#3b7ddd", "#2a9d6a"])):
            c = D[p]["c"]
            y = (c[i + x] / c[i] - 1) * 100
            ax.plot(x, y, color=col, lw=1.6 if p == "BTCUSDT" else 1.0, label=p.replace("USDT", ""))
        ax.axvline(0, color="gray", ls="--")
        ax.axvline(-60, color="gray", ls=":", lw=0.8)
        ax.text(1, ax.get_ylim()[1] * 0.9, " tetik (BTC 60 dk'da ≥%3 düştü)", fontsize=9)
        ax.set_xlabel("dakika (0 = tetik mumunun kapanışı; giriş = sonraki dakikanın açılışı)")
        ax.set_ylabel("tetik anına göre %")
        t = pd.to_datetime(G.T0 + i * G.MS, unit="ms")
        ax.set_title(f"Örnek olay {n}: {t:%Y-%m-%d %H:%M} UTC, BTC 60 dk getirisi {r[i]*100:.2f}%")
        ax.legend()
        fig.tight_layout()
        fig.savefig(os.path.join(G6, f"ornek_olay_{n}.png"), dpi=110)
        plt.close(fig)
    print("charts", [int(i) for i in pick])


def rapor():
    fr = json.load(open(os.path.join(G6, "takipciler.json")))
    sha = open(os.path.join(G6, "takipciler.sha256")).read().split()
    ev = json.load(open(os.path.join(G6, "evren.json")))
    P = pd.read_csv(os.path.join(G6, "a_takipci_profil.csv"))
    XC = pd.read_csv(os.path.join(G6, "a_gecikme.csv"))
    CR = pd.read_csv(os.path.join(G6, "a_coin_olay.csv.gz"))
    EV = pd.read_csv(os.path.join(G6, "a_olaylar.csv"))
    SP = pd.read_csv(os.path.join(G6, "a_hacim_patlamalari.csv"))
    BT = pd.read_csv(os.path.join(G6, "a_hacim_taban.csv"))
    S = pd.read_csv(os.path.join(G6, "b_ozet.csv"))
    C = pd.read_csv(os.path.join(G6, "b_karsilastirma.csv"))
    RS = pd.read_csv(os.path.join(G6, "b_rastgele_ozet.csv"))
    B = pd.read_csv(os.path.join(G6, "b_islemler.csv.gz"))
    at = json.load(open(os.path.join(G6, "b_atilan.json")))
    L = []
    w = L.append
    # spike direction tests (A3)
    dirt = []
    for (wi, T), g in SP.groupby(["w", "T"]):
        dn, up = (g.sonuc == "dusus").sum(), (g.sonuc == "yukselis").sum()
        bt = stats.binomtest(dn, dn + up, 0.5, alternative="greater") if dn + up else None
        base = BT[(BT.w == wi) & (BT["T"] == T)].iloc[0]
        dirt.append(dict(w=wi, T=T, n=len(g), dusus=dn / len(g) * 100, yukselis=up / len(g) * 100, yok=(g.sonuc == "yok").mean() * 100,
                         iki=(g.sonuc == "iki").mean() * 100, taban_d=base.taban_dusus * 100, taban_y=base.taban_yukselis * 100,
                         pay=dn / (dn + up) * 100 if dn + up else np.nan, p1=bt.pvalue if bt else np.nan))
    DT = pd.DataFrame(dirt)
    s1 = S[S.fee == 0.0015]
    c1 = C[C.fee == 0.0015]
    allp = pd.concat([s1.p1, c1.p1, DT.p1]).dropna()
    n_bonf = int((allp < BONF).sum())
    n05 = int((allp < 0.05).sum())

    w("# Görev 6: BTC düşüşlerini takip eden coinler + otomatik takipçi short\n")
    w("## Düz Türkçe özet\n")
    lag0 = (P.gecikme_en_iyi == 0).all()
    pth = CR[CR.coin != "BTCUSDT"]
    w(f"1. **En çok takip edenler ve gecikme.** BTC düşüşünde en yüksek oranla (beta) düşenler: "
      + ", ".join(f"{r.coin.replace('USDT','')} {r.beta_olay:.2f}" for r in P.sort_values('beta_olay', ascending=False).head(5).itertuples())
      + f". En düşük beta: TRX {P.set_index('coin').loc['TRXUSDT','beta_olay']:.2f}, XMR {P.set_index('coin').loc['XMRUSDT','beta_olay']:.2f}. "
      f"**Gecikme yok:** 30 coinin {'hepsinde' if lag0 else 'çoğunda'} 1 dakikalık getirilerde en yüksek korelasyon 0. dakikada (aynı dakika). "
      f"+1 dakika gecikmeli korelasyon ortalama {XC[(XC.cell!='tum')&(XC.lag==1)]['corr'].mean():.3f}; 0'da {XC[(XC.cell!='tum')&(XC.lag==0)]['corr'].mean():.3f}. "
      "Coinler BTC ile aynı dakika içinde hareket ediyor. Dakikalık veride yakalanacak bir gecikme yok.")
    w(f"2. **Tetik geldiğinde coinde düşüş kalmış mı? Kalmamış.** Tetik anında coinler zaten ortalama %{-pth.pre.mean()*100:.1f} düşmüş (BTC'nin ~{(pth.pre/pth.btc_pre).median():.2f} katı). "
      f"Girişten sonra ortalama getiri: 1 saatte %{pth.ret1h.mean()*100:+.2f}, 4 saatte %{pth.ret4h.mean()*100:+.2f}, 24 saatte %{pth.ret24h.mean()*100:+.2f}. "
      "Artı işaret yükseliş, yani short aleyhine. İlk yarıda ortalamada tetikten sonra düşüş değil, geri tepme var. "
      f"\"En iyi takipçiler\" ({', '.join(x.replace('USDT','') for x in fr['en_iyi_5'])}) aslında en az geri tepen, yani düşük betalı coinler oldu.")
    e15 = EV.groupby("cell")[["vol15", "vol15_once"]].median()
    d15 = DT[(DT.w == 15) & (DT["T"] == 0.015)].iloc[0]
    w(f"3. **Hacim.** Düşüş penceresinin İÇİNDE hacim yüksek (15 dk hacim oranı medyan {e15.vol15.min():.1f}–{e15.vol15.max():.1f}×). "
      f"Düşüş başlamadan ÖNCEKİ pencerede normal ({e15.vol15_once.min():.2f}–{e15.vol15_once.max():.2f}×). Yani düşüşler hacimle **geliyor**, ama hacim düşüşü **önceden haber vermiyor**. "
      f"Ters yönden: 15 dk'lık hacim patlamalarının (≥3×) ardından 1 saatte %{d15.dusus:.1f}'i ≥%1.5 düşüşe, %{d15.yukselis:.1f}'i ≥%1.5 yükselişe dönüşüyor, %{d15.yok:.1f}'inde ikisi de olmuyor. "
      f"Rastgele bir dakikada bu oranlar %{d15.taban_d:.1f} / %{d15.taban_y:.1f}. Hacim patlaması oynaklığı iki yönde de yaklaşık 2.5–3 kat artırıyor; yönü belirlemiyor "
      f"(yönlü sonuçlarda düşüş payı %{d15.pay:.0f}, tek yönlü p {d15.p1:.2f}). Satış ağırlıklı patlamalar (taker satış payı, düşen mum hacmi) düşüşe biraz daha sık dönüşüyor; ama patlama anında fiyat da zaten düşüyor.")
    best = s1[s1.grup == "en_iyi"]
    w(f"4. **Strateji (ikinci yarı, dokunulmamış veri):** Takipçi short'u komisyon ve kayma (%0.15) sonrası 16 hücre×çıkış kombinasyonunun {int((best.net_pct>0).sum())} tanesinde artı, "
      f"hiçbiri anlamlı değil (en küçük tek yönlü p {best.p1.min():.2f}). Rastgele short'u, BTC short'unu ve en kötü 5 takipçiyi hiçbir kombinasyonda anlamlı geçmiyor "
      f"(en küçük tek yönlü p: rastgele {c1[c1.kars=='rastgele'].p1.min():.3f}, BTC {c1[c1.kars=='btc'].p1.min():.2f}, en kötü 5 {c1[c1.kars=='en_kotu'].p1.min():.2f}). "
      "Çoğu durumda BTC'nin kendisini short'lamak ve en kötü 5 takipçi, \"en iyi\" listeden daha iyi ya da eşit. Yani ilk yarıdaki sıralama ikinci yarıda bir şey ifade etmiyor. "
      "%0.30 maliyetle hepsi daha kötü. Hacim şartı da sonucu değiştirmiyor: tetiklerin çoğu zaten hacim şartını sağlıyor, çünkü hacim düşüşün kendisinden geliyor.")
    w(f"5. **Toplam test:** Bu görevde {A3_TESTS + B_TESTS} test; birikimli toplam {N_ALL}, Bonferroni eşiği p < {BONF:.6f}. Görev 6'da eşiği geçen test sayısı **{n_bonf}**; "
      f"%5'te nominal anlamlı {n05}/{len(allp)} (şans eseri beklenen ~{0.05*len(allp):.0f}). **Edge yok.**\n")

    w("## Veri ve yöntem\n")
    w(f"- 1 dakikalık USDT-M perp klines (taker alış hacmi dahil) + funding, data.binance.vision, {ev['pencere'][0]} … {ev['pencere'][1]} (36 ay). "
      f"Dosyalar `data/1m/` altında (git'e konmadı), sha256'ları `data/MANIFEST_snapshot.csv`'de (62 dosya).")
    w(f"- Evren: {ev['gun']} günlük USDT hacmine göre en likit coinler; stabil coinler ve endeks/emtia kontratları hariç. Şart: 36 ayın hepsinde 1m verisi olması "
      f"(ilk yarıda sıralama yapılabilsin, ticker yeniden kullanımı olmasın). Seçilen 30 coin: {', '.join(x.replace('USDT','') for x in ev['takipci_adaylari'])}. "
      f"Kısa geçmiş yüzünden atlanan daha likit kontratlar: {len(ev['elenen_kisa_gecmis'])} (ör. HYPE, ENA, TAO, hisse kontratları). "
      "**Yanlılık:** bugünün hacmiyle seçmek geriye dönük bir seçim; yalnızca hangi coinlere bakılacağını belirliyor, sinyali değil.")
    w("- Yarılar: ilk yarı 2023-12-01 … 2025-05-31 (Bölüm A), ikinci yarı 2025-06-01 … 2026-11-30 (Bölüm B). Bölüm A'nın kodu diziyi bölünme noktasında kesip yüklüyor; ikinci yarı fiyatı A'ya giremez.")
    w(f"- Dondurma: `g6/takipciler.json` sha256 `{sha[0]}`, commit `{sha[1]}`. Bölüm B, dosya bu commit'tekiyle bayt bayt aynı değilse çalışmayı reddediyor.")
    w("- Tetik: BTC kapanışı, N dakika önceki kapanışa göre ≥T% aşağı (kapanıştan kapanışa), koşulun ilk sağlandığı dakika. Olaylar arası ≥6 saat ve koşulun yeniden başlaması gerekiyor. "
      "Giriş bir sonraki dakikanın açılışında. 1 dakikalık mumda stop ve hedef birlikte → önce stop. Stop'un üstünde açılan mumda çıkış açılıştan. Funding dahil.\n")

    w("## 1. Takipçi tablosu (ilk yarı)\n")
    cnt = EV.groupby("cell").size()
    w("Olay sayıları (ilk yarı): " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + ". Tablo 4 hücrenin olaylarını birleştiriyor; sıralama metriği hücre ortalamalarının ortalaması.\n")
    w("| sıra | coin | beta (olay) | beta 1s (medyan / regresyon) | beta 24s | tetikte düşmüş % | giriş boşluğu % | ek düşüş 1s % | 4s % | 24s % | MFE 1s % | MAE 1s % | en iyi gecikme | korelasyon 0 dk |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in P.itertuples():
        w(f"| {r.sira} | {r.coin.replace('USDT','')} | {r.beta_olay:.2f} | {r.beta_1h:.2f} / {r.beta_1h_reg:.2f} | {r.beta_24h:.2f} | {r.tetikte_dusmus*100:.2f} | {r.giris_bosluk*100:+.3f} | "
          f"{r.ek_dusus_1h*100:+.2f} | {r.ek_dusus_4h*100:+.2f} | {r.ek_dusus_24h*100:+.2f} | {r.mfe_1h*100:.2f} | {r.mae_1h*100:.2f} | {r.gecikme_en_iyi:+d} dk | {r.corr0:.3f} |")
    w("\n- \"Ek düşüş\" = girişten (tetikten sonraki dakikanın açılışı) sonraki kapanışa kadar coinin düşüşü; **artı = short lehine**. MFE/MAE: girişten sonra en derin düşüş / en yüksek çıkış.")
    w("- Gecikme: olay pencerelerinde (tetikten N+60 dk önce → 60 dk sonra) BTC'nin t dakikasındaki getirisi ile coinin t+k dakikasındaki getirisi arasındaki korelasyon, k = −10…+10. "
      "30 coinin hepsinde en yüksek k = 0. Tüm ilk yarı üzerinde de aynı. 0. dakikaya göre fazlalık 0.")
    path = pth[[f"path{k}" for k in (1, 2, 3, 5, 10, 15, 30)]].mean() * 100
    w("- Girişten sonraki ortalama coin yolu (%, tüm coinler ve olaylar): " + ", ".join(f"{k} dk {v:+.3f}" for k, v in zip((1, 2, 3, 5, 10, 15, 30), path.values))
      + ". İlk dakikalarda süren bir düşüş yok.\n")
    w(f"**Dondurulan liste:** en iyi 5 = {', '.join(fr['en_iyi_5'])}; en kötü 5 = {', '.join(fr['en_kotu_5'])}.\n")

    w("## 2. Hacim\n")
    w("### Düşüşten önce ve düşüş sırasında BTC hacmi (medyan, ×24 saat ortalaması)\n")
    w("| hücre | 5 dk | 15 dk | 60 dk | düşüş başlamadan önceki 5 dk | 15 dk | 60 dk | taker satış payı (düşüş penceresi) |\n|---|---|---|---|---|---|---|---|")
    for cell, g in EV.groupby("cell"):
        w(f"| {cell} | {g.vol5.median():.2f} | {g.vol15.median():.2f} | {g.vol60.median():.2f} | {g.vol5_once.median():.2f} | {g.vol15_once.median():.2f} | {g.vol60_once.median():.2f} | {g.sell_share.median():.2f} |")
    b0 = BT.drop_duplicates("w").set_index("w")
    w("\nRastgele dakikalarda oran dağılımı (medyan / %90 / %99): " + "; ".join(f"{wi} dk {r.oran_q50:.2f} / {r.oran_q90:.2f} / {r.oran_q99:.2f}" for wi, r in b0.iterrows())
      + f". Taker satış payı tabanı ≈ {b0.taban_satis_payi.mean():.2f}.")
    w("\"Düşüş başlamadan önce\" = N dakikalık düşüş penceresinin hemen öncesindeki pencere. Orada hacim normal (~1×). Hacim düşüşle birlikte artıyor, önce değil.\n")
    w("### Ters yön: BTC'deki TÜM hacim patlamaları (≥3×, aralarında ≥60 dk) ve sonraki 1 saat\n")
    w("| pencere | eşik T | patlama sayısı | sonra ≥T düşüş % | ≥T yükseliş % | ikisi de (aynı dakika) % | hiçbiri % | taban düşüş % | taban yükseliş % | yönlü sonuçlarda düşüş payı % | p₁ (düşüş > %50) |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for r in DT.itertuples():
        w(f"| {r.w} dk | %{r.T*100:g} | {r.n} | {r.dusus:.1f} | {r.yukselis:.1f} | {r.iki:.1f} | {r.yok:.1f} | {r.taban_d:.1f} | {r.taban_y:.1f} | {r.pay:.0f} | {pf(r.p1)} |")
    w("\nTaban: ilk yarının her 15. dakikası, aynı \"önce hangisi\" kuralıyla.\n")
    w("### Patlamanın yönü\n")
    w("| pencere | sonraki 1 saat (T=%1.5) | n | taker satış payı | düşen mumların hacim payı | patlama penceresinde BTC getirisi % |\n|---|---|---|---|---|---|")
    for (wi, so), g in SP[SP["T"] == 0.015].groupby(["w", "sonuc"]):
        w(f"| {wi} dk | {so} | {len(g)} | {g.satis_payi.mean():.3f} | {g.dusen_mum_hacmi.mean():.3f} | {g.pencere_getiri.mean()*100:+.2f} |")
    w("\nDüşüşe dönen patlamalarda satış payı daha yüksek. Ancak patlama penceresinde fiyat zaten düşüyor (aynı bilgi). Taban satış payı ≈ 0.50.\n")

    w("## 3. Strateji sonuçları (ikinci yarı)\n")
    w(f"Olay sayıları (ikinci yarı): " + ", ".join(f"{k} {v}" for k, v in B[B.grup=='btc'].groupby('cell').olay.nunique().items())
      + f". Her olayda 5 takipçi (en iyi / en kötü) veya 1 işlem (BTC). Veri boşluğuna denk gelip atılan rastgele işlem: {at['atilan_rastgele']}.")
    w("Çıkışlar: V1 hedef %5 / stop %2.5 / 24 s; V2 hedef = beta × BTC'nin N dk düşüşü, stop = hedefin yarısı, 24 s; V3 sabit 1 s / 4 s, stop yok. "
      "Kazanma: V1/V2'de hedef, V3'te artı getiri. Net R yalnızca stoplu varyantlarda. p: olay bazında kümelenmiş, tek yönlü (net > 0). MDD: olay başına ortalama net %'nin birikimli eğrisinde.\n")
    for fee in G.FEES:
        w(f"### Maliyet %{fee*100:.2f} (gidiş-dönüş komisyon + kayma)\n")
        w("| hücre | çıkış | grup | olay | işlem | kazanma % | net R | net % | coin getirisi % | MDD % | p₁ |\n|---|---|---|---|---|---|---|---|---|---|---|")
        for r in S[S.fee == fee].itertuples():
            w(f"| {r.cell} | {r.var} | {r.grup} | {r.n_olay} | {r.n_islem} | {r.kazanma:.1f} | {'' if pd.isna(r.netR) else f'{r.netR:+.3f}'} | {r.net_pct:+.3f} | {r.coin_getiri_pct:+.3f} | {r.mdd_pct:.1f} | {pf(r.p1)} |")
        w("")
    w("### Dört karşılaştırma (aynı tetik anları; fark = en iyi 5 − karşılaştırma, net %, maliyet %0.15)\n")
    w("| hücre | çıkış | rastgele (fark / p₁) | BTC short (fark / p₁) | en kötü 5 (fark / p₁) | hacim şartlı vs rastgele (olay, fark / p₁) |\n|---|---|---|---|---|---|")
    for (cell, var), g in c1.groupby(["cell", "var"]):
        k = g.set_index("kars")
        f = lambda x: f"{k.loc[x,'fark_pct']:+.3f} / {pf(k.loc[x,'p1'])}"
        w(f"| {cell} | {var} | {f('rastgele')} | {f('btc')} | {f('en_kotu')} | {int(k.loc['hacimli_vs_rastgele','n'])}: {f('hacimli_vs_rastgele')} |")
    w("\n- Rastgele: aynı 5 coinde, ikinci yarıda rastgele 5 dakika, aynı çıkış kuralları ve aynı hedef/stop mesafeleri (V2'de o olayın mesafeleri). Rastgele tarafın SE'si güne göre kümelenmiş.")
    w("- BTC ve en kötü 5: olay bazında eşleştirilmiş fark (olay başına ortalama), t-testi.")
    w(f"- Hacim şartı (A'da donduruldu): tetikten önceki 15 dk BTC hacmi ≥ 3× önceki 24 saatin 15 dk ortalaması. İkinci yarıda tetiklerin %{B[B.grup=='btc'].hacimli.mean()*100:.0f}'i bu şartı sağlıyor.\n")
    w("Rastgele kontrolün kendisi (net %, kazanma %): " + "; ".join(f"{r.cell} {r.var} {r.r_net_pct:+.3f} / {r.r_kazanma:.1f}" for r in RS[(RS.fee == 0.0015) & (RS.grup == 'en_iyi')].itertuples()) + ".\n")

    w("## 4. Çoklu karşılaştırma\n")
    w(f"Bölüm A: {A3_TESTS} test (hacim patlaması yönü: 3 pencere × 2 eşik). Bölüm B: 4 hücre × 4 çıkış × 8 p-değeri (en iyi / en kötü / BTC / hacimli en iyi > 0; rastgele / BTC / en kötü / hacimli-rastgele karşılaştırmaları) = {B_TESTS}. "
      f"Maliyet senaryoları ayrı sayılmadı (önceki görevlerle aynı). Önceki toplam {PRIOR}; **yeni toplam {N_ALL}, Bonferroni p < {BONF:.6f}.** Eşiği geçen: {n_bonf}. "
      f"Nominal p₁<0.05: {n05}/{len(allp)}.\n")
    w("## 5. Grafikler\n")
    w("`g6/ornek_olay_1.png` … `_3.png`: ikinci yarının en derin üç N=60/T=%3 tetiği (seçim kuralı önceden: en büyük BTC düşüşü). BTC ve listenin ilk 3 takipçisi aynı eksende, dakikalık, tetik anı işaretli.\n")
    w("## 6. Sonraki test (çalıştırılmadı)\n")
    for t in ["Tetikten sonra geri tepme (ortalamada coinler tetikten sonra yükseliyor): long yönlü 'aşırı düşüş geri tepmesi' ayrı, önceden kayıtlı bir hipotez olarak yeni veride.",
              "Gecikme dakikanın altında olabilir: saniyelik/aggTrades verisiyle (bu görevde 1 dk) ölçmek.",
              "Hacim şartını düşüş penceresinden ÖNCEKİ pencereye bağlamak (şu anki şart düşüşün kendisini ölçüyor).",
              "Takipçi sıralamasını beta'ya göre değil, beta'dan arındırılmış artık getiriye göre yapmak."]:
        w(f"- {t}")
    w("\n## Yeniden üretim\n```\npython3 gorev6_universe.py   # evren (g6/evren.json)\npython3 gorev6_data.py       # 1m veri + funding, manifest\n"
      "python3 gorev6.py a          # ilk yarı → g6/a_*, g6/takipciler.json (commit'lenip dondurulur)\npython3 gorev6.py b          # ikinci yarı (dondurma kontrolü)\n"
      "python3 gorev6.py grafik; python3 gorev6.py rapor\n```")
    open(os.path.join(HERE, "rapor6.md"), "w").write("\n".join(L) + "\n")
    print("rapor6.md", N_ALL, BONF, n_bonf, n05, len(allp))
