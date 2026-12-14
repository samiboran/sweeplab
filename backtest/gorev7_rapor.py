"""Görev 7 report -> rapor7.md (main 12 variants, stop diagnostics, splits, visual check, post-hoc E4/E5/E6)."""
import importlib.util
import json
import os

import numpy as np
import pandas as pd

import gorev7 as G

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "results")


def notes(name):
    spec = importlib.util.spec_from_file_location("n", os.path.join(HERE, "kontrol", name))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.V


def f(x, d=3):
    return "–" if pd.isna(x) else f"{x:+.{d}f}"


def main():
    S = pd.read_csv(os.path.join(R, "gorev7_ozet.csv"))
    T = pd.read_csv(os.path.join(R, "gorev7_islemler.csv.gz"))
    pre = pd.read_csv(os.path.join(R, "gorev7_ozet_duzeltme_oncesi.csv"))
    # ---- main table
    main_rows = []
    for filt in (True, False):
        for v in [f"{e} {s}" for e, s in G.VARIANTS]:
            a = S[(S.filtre == filt) & (S.varyant == v) & (S.fee == 0.001)].iloc[0]
            b = S[(S.filtre == filt) & (S.varyant == v) & (S.fee == 0.0015)].iloc[0]
            main_rows.append(f"| {'filtreli' if filt else 'filtresiz'} | {v} | {int(a.n)} | {int(a.gun)} | {a.win:.1f} | {a.fair:.1f} | {a.z_day:+.2f} | "
                             f"{f(a.net)} | {f(b.net)} | {f(a.rnet)} | {f(a.fark)} | {a.p_fark1:.2f} | {a.p_day1:.2f} | {f(a.wf1)} / {f(a.wf2)} |")
    # ---- stop diagnostics (filtered, fee 0.10)
    diag = []
    for v in [f"{e} {s}" for e, s in G.VARIANTS]:
        a = S[(S.filtre) & (S.varyant == v) & (S.fee == 0.001)].iloc[0]
        diag.append(f"| {v} | {a.stop_atr_med:.2f} | {a.bosuna:.1f} | {a.r_bosuna:.1f} | {a.mae_p90_kazanan:.2f} | {a.win:.1f} | {a['win_x1.25']:.1f} | {a['win_x1.5']:.1f} | {a['win_x2.0']:.1f} | "
                    f"{a.sb_yedek:.1f} | {a.igne2:.1f} | {a.igne2_mum_med:.0f} |")
    # ---- splits (filtered, fee 0.10), descriptive only
    F = T[T.filtre].copy()
    F["net"] = F.R_gross + F.funding_R - 0.001 / F.stop_pct
    sp = []
    for v in [f"{e} {s}" for e, s in G.VARIANTS]:
        g = F[F.varyant == v].copy()
        for col, name in (("bars_pb", "1. dip → 2. iğne (mum)"), ("depth_atr", "2. iğne derinliği (ATR)")):
            g[col + "_q"] = pd.qcut(g[col].rank(method="first"), 4, labels=["Q1", "Q2", "Q3", "Q4"])
        cells = []
        for lab, m in (("BTC 4h düşüş", g.btc_dusus), ("BTC 4h düşüş değil", ~g.btc_dusus)):
            x = g[m]
            cells.append(f"{f(x.net.mean(), 2)} ({len(x)})")
        for col in ("bars_pb_q", "depth_atr_q"):
            for q in ("Q1", "Q2", "Q3", "Q4"):
                x = g[g[col] == q]
                cells.append(f"{f(x.net.mean(), 2)} ({len(x)})")
        sp.append(f"| {v} | " + " | ".join(cells) + " |")
    qe = {}
    g = F[F.varyant == "E1 Sa"]
    for col in ("bars_pb", "depth_atr"):
        qe[col] = np.quantile(g[col], [0.25, 0.5, 0.75])
    # ---- visual
    V = notes("claude_dip_notlar.py")
    num = json.load(open(os.path.join(HERE, "kontrol", "dip_sayisal.json")))
    vis = []
    for sid, (gen, why, items) in V.items():
        n = num[sid]
        fails = [k for k, x in n["sayisal"].items() if not x["ok"]]
        vis.append(f"| {sid} | {n['grup']} | {n['giris']} | {gen} | {why} | {'hepsi uyuyor' if not fails else 'uymuyor: ' + ', '.join(fails)} |")
    cnt = pd.Series([V[k][0] for k in V if num[k]["grup"] == "Dip örnek"]).value_counts().to_dict()
    # ---- E4
    E4 = pd.read_csv(os.path.join(R, "gorev7_e4_ozet.csv"))
    e4c = pd.read_csv(os.path.join(R, "gorev7_e4_sayim.csv")).sum(numeric_only=True)
    e4t = pd.read_csv(os.path.join(R, "gorev7_e4_islemler.csv.gz"))
    e4 = []
    for r in E4.itertuples():
        e4.append(f"| {'filtreli' if r.filtre else 'filtresiz'} | {r.fee*100:.2f} | {r.n} | {r.win:.1f} | {r.fair:.1f} | {f(r.net)} | {f(r.rnet)} | {r.p_fark1:.2f} | {f(r.wf1)} / {f(r.wf2)} |")
    oc_all = e4t.outcome.value_counts().to_dict()
    oc_f = e4t[e4t.filtre].outcome.value_counts().to_dict()
    # ---- E5
    E5 = pd.read_csv(os.path.join(R, "gorev7_e5_ozet.csv"))
    e5 = []
    for r in E5[(E5.fee == 0.001) & E5.filtre].itertuples():
        e5.append(f"| {r.varyant} | {r.n} | {r.rr_med:.2f} | {r.stop_pct_med:.2f} | {r.win:.1f} | {r.fair:.1f} | {f(r.net)} | {f(r.rnet)} | {r.p_fark1:.3f} | {f(r.wf1)} / {f(r.wf2)} | {r.en_uzun_kayip} |")
    # ---- E6
    E6 = pd.read_csv(os.path.join(R, "gorev7_e6_ozet.csv"))
    C6 = pd.read_csv(os.path.join(R, "gorev7_e6_karsilastirma.csv"))
    lim = json.load(open(os.path.join(R, "gorev7_e6_sinirlar.json")))
    e6 = []
    for r in E6[E6.komisyon == 0.001].itertuples():
        b = E6[(E6.komisyon == 0.0015) & (E6.olcut == r.olcut) & (E6.cikis == r.cikis) & (E6.grup == r.grup)].iloc[0]
        e6.append(f"| {r.olcut} | {r.cikis} | {r.grup} | {r.n} | {r.kazanma:.1f} | {r.basa_bas:.1f} | {f(r.net_R)} | {f(b.net_R)} | {f(r.rastgele_R)} | {r.p_fark1:.2f} | {r.p_net1:.2f} | {f(r.ilk_yari_R)} ({r.ilk_yari_n}) / {f(r.ikinci_yari_R)} ({r.ikinci_yari_n}) |")
    c6 = [f"| {r.olcut} | {r.cikis} | {r.komisyon*100:.2f} | {r.karsilastirma} | {f(r.fark)} | {r.z:+.2f} | {r.p1:.2f} |" for r in C6.itertuples()]
    VY = notes("claude_ydip_notlar.py")
    ny = json.load(open(os.path.join(HERE, "kontrol", "ydip_sayisal.json")))
    yv = pd.crosstab(pd.Series([ny[k]["grup"][:9] for k in VY], name="grup"), pd.Series([VY[k][0] for k in VY], name="Claude"))
    yvt = "\n".join(f"| {g} | " + " | ".join(str(yv.loc[g].get(c, 0)) for c in ("evet", "kısmen", "hayır")) + " |" for g in yv.index)
    b0 = pre[(pre.filtre) & (pre.fee == 0.001)].set_index("varyant")
    b1 = S[(S.filtre) & (S.fee == 0.001)].set_index("varyant")
    fixrows = "\n".join(f"| {v} | {int(b0.n[v])} → {int(b1.n[v])} | {f(b0.net[v])} → {f(b1.net[v])} |" for v in b1.index)

    txt = f"""# Görev 7: Dip tuzağı short (1h) — rapor

**Veri ve yöntem:**
- 11 majör coin, 1h mumlar (2020–2026/11).
- Kurulum sadece 1h'de aranır.
- Ana filtre: 4h short ve 1h short; ikisi de girişte kapanmış mumlardan.
- 6 ana test (E1/E2/E3 × Sa/Sb, filtreli) ve aynı 6'sı filtresiz, toplam 12.
- Hedef 2R, en fazla 5 gün. Başa baş oranı %33,3.
- p değerleri gün kümelemeli. "p fark" rastgele girişe karşı tek yönlüdür. Rastgele kontrol: her işlem için 3 rastgele 1h giriş, aynı stop ve hedef mesafesiyle (ATR cinsinden).
- Kod: `gorev7.py`, `gorev7_charts.py`, `gorev7_e4.py`, `gorev7_e5.py`, `gorev7_e6.py`, `gorev7_e6_charts.py`, `gorev7_rapor.py`.

**Sonuca bakmadan önce sabitlenen yorumlar** (`gorev7.py` docstring):
- 2. iğne: 1. dipten sonra 4–24 mum içinde dibin kesin altına inen ilk mum. Geri alım: o mum ya da sonraki 2 mum dibin üstünde kapanır.
- Her varyant için tek deneme yapılır: seviyeye ilk dokunuş.
- Sa = (dokunan mum ile giriş mumunun büyük olan tepesi) + 0,25×ATR.
- Sb = FVG üst kenarı + 0,25×ATR. FVG yoksa ya da Sb girişin altındaysa Sa kullanılır.
- E3 seviyesi = min(BB orta, FVG alt kenarı).

## Hata kaydı (görsel kontrolden)

**Ne bulundu:** Grafik a9313c1193'te tek bir mum hem 2. iğne, hem geri alım, hem dokunma, hem ret olarak sayılmıştı. Yazılı kural "tepki 2. iğneden **sonra**" diyor; kod bu kurala uymuyordu.

**Ne düzeltildi:**
- Tepki döngüsü artık 2. iğnenin dibini yapan mumdan **sonra** başlıyor (`k > wb`). Kural değiştirilmedi; kod yazılı kurala uydurulmadı, yazılı kurala uyacak şekilde düzeltildi.
- 6.380 sinyalden 76'sı etkilendi. Düzeltme öncesi özet `results/gorev7_ozet_duzeltme_oncesi.csv` dosyasında.

Filtreli, %0,10 komisyon:

| Varyant | n (önce → sonra) | Net R (önce → sonra) |
|---|---|---|
{fixrows}

## 1. On iki varyant

| Filtre | Varyant | n | Gün | Kazanma % | Başa baş % | z (gün) | Net R %0,10 | Net R %0,15 | Rastgele R | Fark | p fark | p net>0 | İleri test 1. / 2. yarı |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
{chr(10).join(main_rows)}

- Hiçbir varyant rastgele girişten anlamlı biçimde iyi değil. En küçük p fark 0,25.
- Hiçbiri Bonferroni eşiğine yaklaşmıyor. Görev 7 sonrası toplam 369 test, eşik 0,000136.
- En iyi görünen E3 Sb: filtreli n = 160, +0,104R, p net>0 = 0,19. Rastgele de +0,061R.

## 2. Stop teşhisi (filtreli, %0,10)

| Varyant | Stop mesafesi ortanca (ATR) | Boşuna stop % | Rastgelede boşuna stop % | Kazananların MAE %90 dilimi (R) | Kazanma % | Stop ×1,25 | ×1,5 | ×2 | Sb yerine Sa kullanılan % | 2. iğne dibine ulaşma % | Ulaşma süresi ortanca (mum) |
|---|---|---|---|---|---|---|---|---|---|---|---|
{chr(10).join(diag)}

- **Boşuna stop:** Stop olan işlemin 5 gün içinde hedefe de ulaştığı durum. Oranı rastgele girişle aynı; stop özellikle kötü yerleştirilmemiş.
- **Kazananların MAE'si:** Kazanan işlemlerin %90'ı stopun 0,73–0,87'sine kadar geri çekiliyor.
- **Stopu genişletmek:** Aynı hedefle stop ×2 yapılınca kazanma oranı %46–53'e çıkıyor. Ama hedef artık 1R olduğu için başa baş %50 oluyor; kazanç yok.
- **2. iğnenin dibine geri dönüş:** İşlemlerin %72–80'inde fiyat 5 gün içinde 2. iğnenin dibine iniyor. Bu, stoptan önce ya da sonra olabilir; dolayısıyla tek başına kârlı bir işlem anlamına gelmiyor.
- **Sb yedekleme:** E1'de FVG çoğu zaman yok, bu yüzden işlemlerin %55'inde Sb yerine Sa kullanıldı.

## 3. Bölünmeler (sadece rapor, filtre değil; filtreli, %0,10, net R ve işlem sayısı)

Çeyrek sınırları her varyantın kendi işlemlerinden hesaplandı. E1 Sa için:
- 1. dip → 2. iğne mesafesi: {', '.join(f'{x:.0f}' for x in qe['bars_pb'])} mum.
- 2. iğne derinliği: {', '.join(f'{x:.2f}' for x in qe['depth_atr'])} ATR.

| Varyant | BTC 4h düşüşte | BTC 4h düşüşte değil | Mesafe Q1 | Q2 | Q3 | Q4 | Derinlik Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|---|---|---|---|---|---|
{chr(10).join(sp)}

İyi görünen hücreler yeni strateji olarak sunulmuyor. Küçük örneklemde gürültü bekleniyor; bunlar ancak yeni veride test edilecek aday olabilir.

## 4. Görsel kontrol (`kontrol.html`, "Dip tuzağı" bölümü)

- 15 rastgele filtreli sinyal + 5 sınır örneği.
- Grafikler giriş mumunda kesildi; sonuç, coin ve tarih gizli. Kör etiketleme setiyle çakışma yok (aynı coin, ±48 saat).
- Sayısal kontrol: 15 örneğin hepsinde 9 madde uyuyor. Sınır örnekleri tam olarak reddedilme nedenlerinde uymuyor.
- Claude'un genel kararı (15 örnek): {', '.join(f'{k} {v}' for k, v in cnt.items())}.
- Senin kararların henüz gelmedi.

| sinyal_id | Grup | Giriş | Claude | Neden | Sayısal |
|---|---|---|---|---|---|
{chr(10).join(vis)}

Görsel bulgular (kural değiştirilmedi; fikirler sonraki test listesinde):
- 1h'deki "1. dip"lerin bir kısmı, belirgin bir dip değil, küçük bir yatay salınımın dibi.
- Bazı ret kapanışları çok zayıf: seviyenin en fazla 0,06×ATR altında.
- Bazı "tepkiler", fiyatın yükselmesi değil, BB orta bandının fiyatın üstüne inmesi.
- "Dolmamış FVG" tanımı (sonraki hiçbir high üst kenara değmedi) büyük ölçüde doldurulmuş boşlukları da kabul ediyor.
- Gözle en temiz örnek, sınır örneği fd9e314afd: 2. iğne 26 mum sonra geldi, kural 24 mum diyor.

## 5. Sonradan eklenen keşif testleri (sonuçlar görüldükten SONRA; test sayısına eklendi, karar vermez)

### E4: 2. dipten sonra FVG'ye ilk dokunuşta limit short (kullanıcı fikri)

- Kurulum aynı. Giriş: FVG alt kenarına ilk dokunuşta, 2. iğneden sonraki 30 mum içinde. Stop FVG üstü + 0,25×ATR, hedef 2R.
- Sayım: {int(e4c.kurulum)} kurulum, {int(e4c.fvg_li)} FVG'li, {int(e4c.fvg_ye_ulasan)} FVG'ye ulaşan, {int(e4c.filtreli)} filtreli.
- Sonuçlar: tümü stop {oc_all.get('stop',0)}, hedef {oc_all.get('target',0)}, süre doldu {oc_all.get('timeout',0)}; filtreli stop {oc_f.get('stop',0)}, hedef {oc_f.get('target',0)}, süre doldu {oc_f.get('timeout',0)}.

| Filtre | Komisyon % | n | Kazanma % | Başa baş % | Net R | Rastgele R | p fark | İleri test 1. / 2. yarı |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(e4)}

Sonuç: Filtreli işlemlerin yaklaşık 3'te 1'i 2R'ye ulaşıyor. Bu başa başın altında ve rastgeleden kötü. Edge yok.

### E5: Yapısal stop ve 3R/4R (kullanıcının işlem yönetimi fikri)

- Yapısal stop: 1. dipten önceki son swing high.
- Hedefler: 2. iğne dibi, 3R ya da 4R.
- Ayrıca orijinal Sa stopuyla 3R ve 4R.

Filtreli, %0,10:

| Varyant | n | R (ortanca) | Stop % (ortanca) | Kazanma % | Başa baş % | Net R | Rastgele R | p fark | İleri test 1. / 2. yarı | En uzun kayıp serisi |
|---|---|---|---|---|---|---|---|---|---|---|
{chr(10).join(e5)}

Notlar:
- Yapısal stopla 2. iğne dibi hedefi ortalama yalnızca 0,5–0,7R'a denk geliyor.
- 3R/4R'deki hafif artı, 5 günlük süre dolduğunda hâlâ kârda olan işlemlerden geliyor. En küçük p 0,043; 30 test içinde anlamsız.
- İşlem başına %30 risk her varyantta hesabı sıfırlıyor (bileşik büyüme negatif).

### E6: Yavaş düşüşle gelen hafif çift dip + FVG (kullanıcı fikri)

**Kurulum ve ölçüler:**
- Kurulum E4 ile birebir aynı.
- İki çıkış: 2R (FVG stopu) ve 3R (yapısal stop + 0,25×ATR).
- Düşüş hızı = (swing high − 1. dip) / ATR(1. dipte) / mum sayısı.
- En büyük tek mum = düşüş boyunca en büyük mum gövdesi / ATR.

**Çeyrek sınırları:**
- Filtreli 2R sinyallerinin ilk yarısından hesaplandı. İkinci yarı {lim['ikinci_yari_baslangic'][:10]}'den başlıyor.
- Hız: {', '.join(f'{x:.3f}' for x in lim['sinirlar']['hiz'])}.
- En büyük mum: {', '.join(f'{x:.2f}' for x in lim['sinirlar']['en_buyuk'])}.
- Q1 en yavaş / en küçük mum.

Filtreli, %0,10 (%0,15 ayrı sütunda):

| Ölçüt | Çıkış | Grup | n | Kazanma % | Başa baş % | Net R %0,10 | Net R %0,15 | Rastgele R | p fark | p net>0 | 1. yarı (n) / 2. yarı (n) |
|---|---|---|---|---|---|---|---|---|---|---|---|
{chr(10).join(e6)}

Ana soru — yavaş grup, sert gruptan iyi mi? (tek yönlü, gün kümelemeli):

| Ölçüt | Çıkış | Komisyon % | Karşılaştırma | Fark R | z | p (yavaş daha iyi) |
|---|---|---|---|---|---|---|
{chr(10).join(c6)}

- **2R çıkışta yavaş yarı sert yarıdan iyi değil, aksine kötü:** Q1+Q2 −0,19R, Q3+Q4 −0,07R.
- **"En büyük tek mum" ölçütünde ters yön daha belirgin:** Küçük mumlu (yavaş) düşüşler, büyük mumlu (sert) düşüşlerden kötü. Q1 − (Q3+Q4) = −0,33R, z −2,3. Bu, hipotezin tersi yönde ve sonradan bakılmış bir bulgu.
- **3R'da Q1 nominal olarak iyi görünüyor:** +0,207R, p net>0 = 0,04, rastgeleye karşı p 0,09. Ama Q2 −0,209R. 6 test ve toplam 437 test içinde bu tutarlı değil; Bonferroni eşiği 0,000114.
- **Görsel kontrol** (`kontrol.html` "Yavaş dip" bölümü, 15 grafik; senin kararın bekleniyor). Claude'un kararı:

| Grup | evet | kısmen | hayır |
|---|---|---|---|
{yvt}

  - Q1'deki 10 grafiğin yalnızca 3'ü, kastedilen "yavaş, kademeli düşüş + hafif çift dip"e tam uyuyor. Çoğunda düşüşün içinde 1–2 sert mum var, ya da önce sert düşüş sonra yatay sürünme görülüyor.
  - **Ölçüt sorunu:** ATR 1. dipte ölçüldüğü için çöküş mumları ATR'yi şişiriyor; sert bir çöküş "yavaş" görünebiliyor (ad7f8b3809). Tanım sonuçtan sonra değiştirilmedi; aşağıda sonraki test fikri olarak yazıldı.

**E6 sonucu:** Yavaş düşüş grubu, sert gruptan ve rastgeleden daha iyi değil. Edge yok.

## Test sayacı

| Aşama | Eklenen | Kümülatif | Bonferroni eşiği |
|---|---|---|---|
| Görev 6 sonrası | | 357 | 0,000140 |
| Görev 7 (12 varyant) | 12 | 369 | 0,000136 |
| E4 | 2 | 371 | |
| E5 | 30 | 401 | |
| Zayıf coin Test A (ön kayıtlı) | 1 | 402 | |
| Görev 8 (keşif) | 29 | 431 | |
| E6 | 6 | **437** | **0,000114** |

## Düz Türkçe özet

- **Dip tuzağı short'un 12 varyantında edge yok.** Kazanma oranları başa başa (%33) yakın. Komisyonla hepsi sıfıra yakın ya da eksi. Hiçbiri rastgele girişten anlamlı biçimde iyi değil.
- **Stop yeri sorun değil.** Boşuna stop oranı rastgeleyle aynı. Stopu genişletmek kazanma oranını artırıyor ama R'ı düşürüyor; net sonuç değişmiyor.
- **Fiyat çoğu zaman 2. iğnenin dibine geri dönüyor (%72–80), ama bu kâr demek değil.** Önce stopa değebiliyor ya da hedef stop mesafesinin çok altında kalıyor.
- **Sonradan eklenen E4, E5, E6'nın hiçbiri edge göstermiyor.** Yavaş düşüş fikri (E6) veride desteklenmiyor; ters yönde hafif bir işaret var.
- **Edge yok.**

## Sonraki test listesi (bu veride denenmedi)

- 2. iğne için 24 mum sınırını genişletmek (fd9e314afd gibi örnekler).
- "Dolmamış FVG" için daha sıkı bir tanım: boşluğun yarısından fazlası doldurulmamış olmalı.
- Ret kapanışı için en az bir derinlik şartı (örneğin seviyenin 0,2×ATR altında).
- Yavaş düşüş hızını, swing high'taki (düşüş öncesi) ATR ile ölçmek.
- 4h EMA/tepe yapısal stop + 3R/4R, yeni veride, işlem başına risk ≤%2.
"""
    open(os.path.join(HERE, "rapor7.md"), "w").write(txt)
    print("rapor7.md", len(txt))


if __name__ == "__main__":
    main()
