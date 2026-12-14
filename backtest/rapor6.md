# Görev 6: BTC düşüşlerini takip eden coinler + otomatik takipçi short

## Düz Türkçe özet

1. **En çok takip edenler ve gecikme.** BTC düşüşünde en yüksek oranla (beta) düşenler: 1000PEPE 1.64, WLD 1.41, FET 1.39, DOGE 1.38, NEAR 1.36. En düşük beta: TRX 0.38, XMR 0.51. **Gecikme yok:** 30 coinin hepsinde 1 dakikalık getirilerde en yüksek korelasyon 0. dakikada (aynı dakika). +1 dakika gecikmeli korelasyon ortalama 0.046; 0'da 0.697. Coinler BTC ile aynı dakika içinde hareket ediyor. Dakikalık veride yakalanacak bir gecikme yok.
2. **Tetik geldiğinde coinde düşüş kalmış mı? Kalmamış.** Tetik anında coinler zaten ortalama %2.4 düşmüş (BTC'nin ~1.17 katı). Girişten sonra ortalama getiri: 1 saatte %+0.15, 4 saatte %+0.41, 24 saatte %+1.33. Artı işaret yükseliş, yani short aleyhine. İlk yarıda ortalamada tetikten sonra düşüş değil, geri tepme var. "En iyi takipçiler" (XMR, TRX, XRP, LIT, LINK) aslında en az geri tepen, yani düşük betalı coinler oldu.
3. **Hacim.** Düşüş penceresinin İÇİNDE hacim yüksek (15 dk hacim oranı medyan 3.1–9.3×). Düşüş başlamadan ÖNCEKİ pencerede normal (1.02–1.32×). Yani düşüşler hacimle **geliyor**, ama hacim düşüşü **önceden haber vermiyor**. Ters yönden: 15 dk'lık hacim patlamalarının (≥3×) ardından 1 saatte %8.1'i ≥%1.5 düşüşe, %7.4'i ≥%1.5 yükselişe dönüşüyor, %84.5'inde ikisi de olmuyor. Rastgele bir dakikada bu oranlar %3.0 / %2.6. Hacim patlaması oynaklığı iki yönde de yaklaşık 2.5–3 kat artırıyor; yönü belirlemiyor (yönlü sonuçlarda düşüş payı %53, tek yönlü p 0.21). Satış ağırlıklı patlamalar (taker satış payı, düşen mum hacmi) düşüşe biraz daha sık dönüşüyor; ama patlama anında fiyat da zaten düşüyor.
4. **Strateji (ikinci yarı, dokunulmamış veri):** Takipçi short'u komisyon ve kayma (%0.15) sonrası 16 hücre×çıkış kombinasyonunun 0 tanesinde artı, hiçbiri anlamlı değil (en küçük tek yönlü p 0.59). Rastgele short'u, BTC short'unu ve en kötü 5 takipçiyi hiçbir kombinasyonda anlamlı geçmiyor (en küçük tek yönlü p: rastgele 0.062, BTC 0.13, en kötü 5 0.33). Çoğu durumda BTC'nin kendisini short'lamak ve en kötü 5 takipçi, "en iyi" listeden daha iyi ya da eşit. Yani ilk yarıdaki sıralama ikinci yarıda bir şey ifade etmiyor. %0.30 maliyetle hepsi daha kötü. Hacim şartı da sonucu değiştirmiyor: tetiklerin çoğu zaten hacim şartını sağlıyor, çünkü hacim düşüşün kendisinden geliyor.
5. **Toplam test:** Bu görevde 134 test; birikimli toplam 357, Bonferroni eşiği p < 0.000140. Görev 6'da eşiği geçen test sayısı **0**; %5'te nominal anlamlı 1/134 (şans eseri beklenen ~7). **Edge yok.**

## Veri ve yöntem

- 1 dakikalık USDT-M perp klines (taker alış hacmi dahil) + funding, data.binance.vision, 2023-12 … 2026-11 (36 ay). Dosyalar `data/1m/` altında (git'e konmadı), sha256'ları `data/MANIFEST_snapshot.csv`'de (62 dosya).
- Evren: 2026-12-12 günlük USDT hacmine göre en likit coinler; stabil coinler ve endeks/emtia kontratları hariç. Şart: 36 ayın hepsinde 1m verisi olması (ilk yarıda sıralama yapılabilsin, ticker yeniden kullanımı olmasın). Seçilen 30 coin: ETH, SOL, ZEC, XRP, NEAR, BNB, 1000PEPE, DOGE, LTC, AAVE, QNT, AVAX, LINK, JOE, ADA, SUI, UNI, XMR, ARB, ALGO, IOTX, BCH, WLD, FIL, TRX, XLM, TIA, WOO, LIT, FET. Kısa geçmiş yüzünden atlanan daha likit kontratlar: 59 (ör. HYPE, ENA, TAO, hisse kontratları). **Yanlılık:** bugünün hacmiyle seçmek geriye dönük bir seçim; yalnızca hangi coinlere bakılacağını belirliyor, sinyali değil.
- Yarılar: ilk yarı 2023-12-01 … 2025-05-31 (Bölüm A), ikinci yarı 2025-06-01 … 2026-11-30 (Bölüm B). Bölüm A'nın kodu diziyi bölünme noktasında kesip yüklüyor; ikinci yarı fiyatı A'ya giremez.
- Dondurma: `g6/takipciler.json` sha256 `72921b37e11dc1ea0d50eb598485ad8351974ef458f6ef280bf26614766d79ec`, commit `fef7900829207a65fab52cb42911a82f47f91071`. Bölüm B, dosya bu commit'tekiyle bayt bayt aynı değilse çalışmayı reddediyor.
- Tetik: BTC kapanışı, N dakika önceki kapanışa göre ≥T% aşağı (kapanıştan kapanışa), koşulun ilk sağlandığı dakika. Olaylar arası ≥6 saat ve koşulun yeniden başlaması gerekiyor. Giriş bir sonraki dakikanın açılışında. 1 dakikalık mumda stop ve hedef birlikte → önce stop. Stop'un üstünde açılan mumda çıkış açılıştan. Funding dahil.

## 1. Takipçi tablosu (ilk yarı)

Olay sayıları (ilk yarı): N15_T1.5 134, N15_T3 21, N60_T1.5 323, N60_T3 61. Tablo 4 hücrenin olaylarını birleştiriyor; sıralama metriği hücre ortalamalarının ortalaması.

| sıra | coin | beta (olay) | beta 1s (medyan / regresyon) | beta 24s | tetikte düşmüş % | giriş boşluğu % | ek düşüş 1s % | 4s % | 24s % | MFE 1s % | MAE 1s % | en iyi gecikme | korelasyon 0 dk |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | XMR | 0.51 | 0.62 / 0.78 | 0.68 | -1.12 | -0.000 | +0.13 | +0.05 | -0.36 | 1.34 | 0.89 | +0 dk | 0.508 |
| 2 | TRX | 0.38 | 0.36 / 0.43 | 0.45 | -0.94 | -0.000 | +0.08 | -0.03 | -0.61 | 0.82 | 0.51 | +0 dk | 0.614 |
| 3 | XRP | 1.04 | 1.02 / 1.38 | 1.08 | -2.27 | +0.001 | -0.05 | -0.44 | -1.62 | 1.98 | 1.35 | +0 dk | 0.704 |
| 4 | LIT | 1.08 | 0.84 / 1.55 | 1.02 | -2.14 | +0.006 | -0.02 | -0.33 | -0.73 | 1.95 | 1.32 | +0 dk | 0.594 |
| 5 | LINK | 1.25 | 1.17 / 1.45 | 1.36 | -2.54 | +0.001 | -0.02 | -0.17 | -1.00 | 1.99 | 1.45 | +0 dk | 0.758 |
| 6 | IOTX | 1.25 | 1.22 / 1.51 | 1.12 | -2.54 | -0.003 | -0.06 | -0.28 | -1.03 | 2.19 | 1.64 | +0 dk | 0.677 |
| 7 | XLM | 0.97 | 1.01 / 1.17 | 1.07 | -2.12 | +0.000 | -0.02 | -0.28 | -1.20 | 1.80 | 1.23 | +0 dk | 0.701 |
| 8 | ETH | 1.08 | 1.02 / 1.13 | 1.02 | -2.13 | -0.001 | -0.04 | -0.06 | -0.82 | 1.58 | 1.12 | +0 dk | 0.794 |
| 9 | DOGE | 1.38 | 1.13 / 1.52 | 1.51 | -2.90 | +0.002 | -0.03 | -0.36 | -1.22 | 2.25 | 1.60 | +0 dk | 0.731 |
| 10 | ADA | 1.24 | 1.12 / 1.35 | 1.30 | -2.63 | +0.002 | -0.10 | -0.25 | -1.21 | 1.98 | 1.50 | +0 dk | 0.727 |
| 11 | ALGO | 1.26 | 1.23 / 1.54 | 1.30 | -2.64 | +0.002 | -0.08 | -0.35 | -1.48 | 2.16 | 1.59 | +0 dk | 0.710 |
| 12 | UNI | 1.22 | 1.17 / 1.47 | 1.24 | -2.49 | -0.001 | -0.07 | -0.33 | -1.49 | 2.04 | 1.52 | +0 dk | 0.723 |
| 13 | BNB | 0.83 | 0.84 / 0.93 | 0.74 | -1.65 | +0.002 | -0.10 | -0.33 | -1.01 | 1.29 | 0.96 | +0 dk | 0.758 |
| 14 | JOE | 1.33 | 1.30 / 1.58 | 1.43 | -2.78 | +0.005 | -0.18 | -0.52 | -1.25 | 2.23 | 1.79 | +0 dk | 0.687 |
| 15 | AAVE | 1.24 | 1.27 / 1.46 | 1.50 | -2.53 | +0.001 | -0.15 | -0.38 | -2.04 | 2.00 | 1.63 | +0 dk | 0.722 |
| 16 | ZEC | 1.07 | 1.23 / 1.37 | 1.26 | -2.22 | +0.007 | -0.19 | -0.62 | -1.41 | 1.98 | 1.61 | +0 dk | 0.645 |
| 17 | LTC | 1.07 | 1.09 / 1.24 | 1.01 | -2.21 | +0.002 | -0.17 | -0.40 | -1.18 | 1.79 | 1.41 | +0 dk | 0.735 |
| 18 | QNT | 1.00 | 1.01 / 1.15 | 0.96 | -2.08 | +0.003 | -0.15 | -0.32 | -1.31 | 1.76 | 1.37 | +0 dk | 0.681 |
| 19 | BCH | 1.11 | 1.10 / 1.13 | 1.15 | -2.27 | -0.000 | -0.17 | -0.27 | -1.13 | 1.82 | 1.46 | +0 dk | 0.713 |
| 20 | WOO | 1.36 | 1.27 / 1.53 | 1.40 | -2.82 | -0.000 | -0.16 | -0.38 | -0.76 | 2.25 | 1.72 | +0 dk | 0.702 |
| 21 | AVAX | 1.32 | 1.19 / 1.45 | 1.45 | -2.67 | +0.000 | -0.15 | -0.39 | -1.28 | 2.05 | 1.61 | +0 dk | 0.750 |
| 22 | NEAR | 1.36 | 1.23 / 1.50 | 1.42 | -2.79 | +0.003 | -0.23 | -0.51 | -1.20 | 2.23 | 1.85 | +0 dk | 0.724 |
| 23 | WLD | 1.41 | 1.28 / 1.61 | 1.40 | -2.98 | -0.003 | -0.25 | -0.48 | -1.26 | 2.60 | 2.05 | +0 dk | 0.651 |
| 24 | FIL | 1.26 | 1.26 / 1.42 | 1.22 | -2.65 | +0.002 | -0.17 | -0.48 | -0.87 | 2.13 | 1.56 | +0 dk | 0.723 |
| 25 | SOL | 1.27 | 1.15 / 1.30 | 1.48 | -2.55 | +0.001 | -0.23 | -0.53 | -1.67 | 1.93 | 1.61 | +0 dk | 0.781 |
| 26 | SUI | 1.31 | 1.33 / 1.48 | 1.58 | -2.70 | +0.000 | -0.35 | -0.86 | -2.70 | 2.28 | 1.95 | +0 dk | 0.680 |
| 27 | ARB | 1.26 | 1.20 / 1.38 | 1.17 | -2.68 | -0.001 | -0.34 | -0.52 | -1.23 | 2.12 | 1.77 | +0 dk | 0.688 |
| 28 | FET | 1.39 | 1.26 / 1.39 | 1.45 | -2.80 | +0.003 | -0.47 | -0.75 | -2.16 | 2.20 | 2.13 | +0 dk | 0.681 |
| 29 | TIA | 1.35 | 1.18 / 1.30 | 1.46 | -2.74 | +0.003 | -0.50 | -0.96 | -2.45 | 2.31 | 2.11 | +0 dk | 0.676 |
| 30 | 1000PEPE | 1.64 | 1.59 / 1.75 | 1.50 | -3.50 | -0.000 | -0.39 | -0.69 | -2.08 | 2.77 | 2.44 | +0 dk | 0.677 |

- "Ek düşüş" = girişten (tetikten sonraki dakikanın açılışı) sonraki kapanışa kadar coinin düşüşü; **artı = short lehine**. MFE/MAE: girişten sonra en derin düşüş / en yüksek çıkış.
- Gecikme: olay pencerelerinde (tetikten N+60 dk önce → 60 dk sonra) BTC'nin t dakikasındaki getirisi ile coinin t+k dakikasındaki getirisi arasındaki korelasyon, k = −10…+10. 30 coinin hepsinde en yüksek k = 0. Tüm ilk yarı üzerinde de aynı. 0. dakikaya göre fazlalık 0.
- Girişten sonraki ortalama coin yolu (%, tüm coinler ve olaylar): 1 dk +0.090, 2 dk +0.070, 3 dk +0.067, 5 dk +0.078, 10 dk +0.091, 15 dk +0.016, 30 dk +0.035. İlk dakikalarda süren bir düşüş yok.

**Dondurulan liste:** en iyi 5 = XMRUSDT, TRXUSDT, XRPUSDT, LITUSDT, LINKUSDT; en kötü 5 = SUIUSDT, ARBUSDT, FETUSDT, TIAUSDT, 1000PEPEUSDT.

## 2. Hacim

### Düşüşten önce ve düşüş sırasında BTC hacmi (medyan, ×24 saat ortalaması)

| hücre | 5 dk | 15 dk | 60 dk | düşüş başlamadan önceki 5 dk | 15 dk | 60 dk | taker satış payı (düşüş penceresi) |
|---|---|---|---|---|---|---|---|
| N15_T1.5 | 7.99 | 4.74 | 2.33 | 1.30 | 1.18 | 1.25 | 0.59 |
| N15_T3 | 15.18 | 9.30 | 3.92 | 1.24 | 1.32 | 1.46 | 0.60 |
| N60_T1.5 | 4.03 | 3.07 | 2.11 | 0.96 | 1.02 | 1.01 | 0.55 |
| N60_T3 | 6.53 | 5.13 | 3.39 | 0.94 | 1.15 | 1.04 | 0.55 |

Rastgele dakikalarda oran dağılımı (medyan / %90 / %99): 5 dk 0.63 / 2.15 / 6.99; 15 dk 0.68 / 2.15 / 6.22; 60 dk 0.74 / 2.12 / 5.24. Taker satış payı tabanı ≈ 0.50.
"Düşüş başlamadan önce" = N dakikalık düşüş penceresinin hemen öncesindeki pencere. Orada hacim normal (~1×). Hacim düşüşle birlikte artıyor, önce değil.

### Ters yön: BTC'deki TÜM hacim patlamaları (≥3×, aralarında ≥60 dk) ve sonraki 1 saat

| pencere | eşik T | patlama sayısı | sonra ≥T düşüş % | ≥T yükseliş % | ikisi de (aynı dakika) % | hiçbiri % | taban düşüş % | taban yükseliş % | yönlü sonuçlarda düşüş payı % | p₁ (düşüş > %50) |
|---|---|---|---|---|---|---|---|---|---|---|
| 5 dk | %1.5 | 3339 | 6.7 | 5.9 | 0.0 | 87.4 | 3.0 | 2.6 | 53 | 0.0943 |
| 5 dk | %3 | 3339 | 1.2 | 0.7 | 0.0 | 98.1 | 0.4 | 0.3 | 62 | 0.0385 |
| 15 dk | %1.5 | 1931 | 8.1 | 7.4 | 0.0 | 84.5 | 3.0 | 2.6 | 53 | 0.2091 |
| 15 dk | %3 | 1931 | 1.4 | 1.2 | 0.0 | 97.4 | 0.4 | 0.3 | 54 | 0.3359 |
| 60 dk | %1.5 | 945 | 10.4 | 9.6 | 0.0 | 80.0 | 3.0 | 2.6 | 52 | 0.3313 |
| 60 dk | %3 | 945 | 2.3 | 1.4 | 0.0 | 96.3 | 0.4 | 0.3 | 63 | 0.0877 |

Taban: ilk yarının her 15. dakikası, aynı "önce hangisi" kuralıyla.

### Patlamanın yönü

| pencere | sonraki 1 saat (T=%1.5) | n | taker satış payı | düşen mumların hacim payı | patlama penceresinde BTC getirisi % |
|---|---|---|---|---|---|
| 5 dk | dusus | 225 | 0.560 | 0.649 | -0.24 |
| 5 dk | yok | 2917 | 0.499 | 0.500 | -0.00 |
| 5 dk | yukselis | 197 | 0.480 | 0.450 | +0.01 |
| 15 dk | dusus | 157 | 0.540 | 0.610 | -0.36 |
| 15 dk | yok | 1632 | 0.501 | 0.503 | -0.02 |
| 15 dk | yukselis | 142 | 0.490 | 0.469 | -0.14 |
| 60 dk | dusus | 98 | 0.517 | 0.549 | -0.64 |
| 60 dk | yok | 756 | 0.502 | 0.505 | -0.05 |
| 60 dk | yukselis | 91 | 0.497 | 0.491 | -0.20 |

Düşüşe dönen patlamalarda satış payı daha yüksek. Ancak patlama penceresinde fiyat zaten düşüyor (aynı bilgi). Taban satış payı ≈ 0.50.

## 3. Strateji sonuçları (ikinci yarı)

Olay sayıları (ikinci yarı): N15_T1.5 81, N15_T3 6, N60_T1.5 202, N60_T3 25. Her olayda 5 takipçi (en iyi / en kötü) veya 1 işlem (BTC). Veri boşluğuna denk gelip atılan rastgele işlem: 6.
Çıkışlar: V1 hedef %5 / stop %2.5 / 24 s; V2 hedef = beta × BTC'nin N dk düşüşü, stop = hedefin yarısı, 24 s; V3 sabit 1 s / 4 s, stop yok. Kazanma: V1/V2'de hedef, V3'te artı getiri. Net R yalnızca stoplu varyantlarda. p: olay bazında kümelenmiş, tek yönlü (net > 0). MDD: olay başına ortalama net %'nin birikimli eğrisinde.

### Maliyet %0.15 (gidiş-dönüş komisyon + kayma)

| hücre | çıkış | grup | olay | işlem | kazanma % | net R | net % | coin getirisi % | MDD % | p₁ |
|---|---|---|---|---|---|---|---|---|---|---|
| N15_T1.5 | V1 | en_iyi | 81 | 405 | 18.3 | -0.067 | -0.168 | -0.014 | 27.8 | 0.7766 |
| N15_T1.5 | V1 | en_kotu | 81 | 405 | 29.1 | +0.016 | +0.039 | +0.195 | 27.1 | 0.4522 |
| N15_T1.5 | V1 | btc | 81 | 81 | 14.8 | +0.003 | +0.007 | +0.151 | 28.6 | 0.4909 |
| N15_T1.5 | V1 | en_iyi_hacimli | 70 | 350 | 15.1 | -0.146 | -0.365 | -0.213 | 36.6 | 0.9482 |
| N15_T1.5 | V2 | en_iyi | 81 | 405 | 35.3 | -0.150 | -0.095 | +0.056 | 13.3 | 0.8756 |
| N15_T1.5 | V2 | en_kotu | 81 | 405 | 38.3 | +0.026 | +0.033 | +0.184 | 17.0 | 0.4222 |
| N15_T1.5 | V2 | btc | 81 | 81 | 35.8 | -0.015 | -0.055 | +0.094 | 9.5 | 0.6600 |
| N15_T1.5 | V2 | en_iyi_hacimli | 70 | 350 | 36.3 | -0.118 | -0.076 | +0.075 | 10.5 | 0.8031 |
| N15_T1.5 | V3_1h | en_iyi | 81 | 405 | 45.9 |  | -0.193 | -0.043 | 22.8 | 0.8586 |
| N15_T1.5 | V3_1h | en_kotu | 81 | 405 | 47.4 |  | +0.127 | +0.277 | 23.2 | 0.3704 |
| N15_T1.5 | V3_1h | btc | 81 | 81 | 48.1 |  | -0.021 | +0.128 | 8.4 | 0.5743 |
| N15_T1.5 | V3_1h | en_iyi_hacimli | 70 | 350 | 44.9 |  | -0.172 | -0.022 | 19.6 | 0.8069 |
| N15_T1.5 | V3_4h | en_iyi | 81 | 405 | 46.7 |  | -0.136 | +0.014 | 25.2 | 0.7163 |
| N15_T1.5 | V3_4h | en_kotu | 81 | 405 | 51.6 |  | +0.199 | +0.353 | 28.7 | 0.3184 |
| N15_T1.5 | V3_4h | btc | 81 | 81 | 53.1 |  | +0.085 | +0.233 | 14.6 | 0.3367 |
| N15_T1.5 | V3_4h | en_iyi_hacimli | 70 | 350 | 46.0 |  | -0.193 | -0.043 | 25.5 | 0.7793 |
| N15_T3 | V1 | en_iyi | 6 | 30 | 13.3 | -0.225 | -0.563 | -0.401 | 8.7 | 0.6890 |
| N15_T3 | V1 | en_kotu | 6 | 30 | 26.7 | -0.259 | -0.648 | -0.500 | 10.6 | 0.6775 |
| N15_T3 | V1 | btc | 6 | 6 | 33.3 | +0.101 | +0.252 | +0.398 | 5.3 | 0.4367 |
| N15_T3 | V1 | en_iyi_hacimli | 6 | 30 | 13.3 | -0.225 | -0.563 | -0.401 | 8.7 | 0.6890 |
| N15_T3 | V2 | en_iyi | 6 | 30 | 33.3 | -0.082 | -0.505 | -0.348 | 4.6 | 0.8197 |
| N15_T3 | V2 | en_kotu | 6 | 30 | 23.3 | -0.368 | -0.806 | -0.657 | 9.6 | 0.7504 |
| N15_T3 | V2 | btc | 6 | 6 | 16.7 | -0.594 | -0.964 | -0.814 | 7.0 | 0.8624 |
| N15_T3 | V2 | en_iyi_hacimli | 6 | 30 | 33.3 | -0.082 | -0.505 | -0.348 | 4.6 | 0.8197 |
| N15_T3 | V3_1h | en_iyi | 6 | 30 | 33.3 |  | -0.982 | -0.832 | 7.4 | 0.8311 |
| N15_T3 | V3_1h | en_kotu | 6 | 30 | 16.7 |  | -0.358 | -0.208 | 12.9 | 0.5517 |
| N15_T3 | V3_1h | btc | 6 | 6 | 0.0 |  | -1.627 | -1.477 | 9.8 | 0.9989 |
| N15_T3 | V3_1h | en_iyi_hacimli | 6 | 30 | 33.3 |  | -0.982 | -0.832 | 7.4 | 0.8311 |
| N15_T3 | V3_4h | en_iyi | 6 | 30 | 40.0 |  | -1.364 | -1.203 | 9.5 | 0.8234 |
| N15_T3 | V3_4h | en_kotu | 6 | 30 | 33.3 |  | -0.246 | -0.086 | 9.5 | 0.5425 |
| N15_T3 | V3_4h | btc | 6 | 6 | 16.7 |  | -1.205 | -1.057 | 9.2 | 0.8594 |
| N15_T3 | V3_4h | en_iyi_hacimli | 6 | 30 | 40.0 |  | -1.364 | -1.203 | 9.5 | 0.8234 |
| N60_T1.5 | V1 | en_iyi | 202 | 1010 | 16.5 | -0.016 | -0.040 | +0.112 | 29.8 | 0.6177 |
| N60_T1.5 | V1 | en_kotu | 202 | 1010 | 28.9 | +0.050 | +0.125 | +0.280 | 37.9 | 0.2682 |
| N60_T1.5 | V1 | btc | 202 | 202 | 13.9 | +0.103 | +0.259 | +0.402 | 23.1 | 0.0744 |
| N60_T1.5 | V1 | en_iyi_hacimli | 137 | 685 | 14.6 | -0.031 | -0.078 | +0.072 | 28.7 | 0.6962 |
| N60_T1.5 | V2 | en_iyi | 202 | 1010 | 36.1 | -0.121 | -0.072 | +0.079 | 20.3 | 0.9352 |
| N60_T1.5 | V2 | en_kotu | 202 | 1010 | 37.6 | -0.006 | -0.008 | +0.143 | 26.9 | 0.5319 |
| N60_T1.5 | V2 | btc | 202 | 202 | 37.1 | +0.011 | -0.006 | +0.142 | 15.5 | 0.5297 |
| N60_T1.5 | V2 | en_iyi_hacimli | 137 | 685 | 36.5 | -0.101 | -0.054 | +0.096 | 14.8 | 0.8209 |
| N60_T1.5 | V3_1h | en_iyi | 202 | 1010 | 45.7 |  | -0.190 | -0.040 | 40.1 | 0.9950 |
| N60_T1.5 | V3_1h | en_kotu | 202 | 1010 | 47.3 |  | -0.191 | -0.040 | 43.6 | 0.9359 |
| N60_T1.5 | V3_1h | btc | 202 | 202 | 47.5 |  | -0.147 | +0.002 | 33.2 | 0.9847 |
| N60_T1.5 | V3_1h | en_iyi_hacimli | 137 | 685 | 44.7 |  | -0.202 | -0.052 | 28.9 | 0.9907 |
| N60_T1.5 | V3_4h | en_iyi | 202 | 1010 | 46.5 |  | -0.133 | +0.017 | 37.5 | 0.8722 |
| N60_T1.5 | V3_4h | en_kotu | 202 | 1010 | 47.8 |  | -0.156 | -0.004 | 54.3 | 0.7840 |
| N60_T1.5 | V3_4h | btc | 202 | 202 | 49.0 |  | -0.020 | +0.128 | 26.2 | 0.5745 |
| N60_T1.5 | V3_4h | en_iyi_hacimli | 137 | 685 | 47.6 |  | -0.125 | +0.024 | 27.8 | 0.8150 |
| N60_T3 | V1 | en_iyi | 25 | 125 | 16.8 | -0.123 | -0.308 | -0.147 | 16.5 | 0.7706 |
| N60_T3 | V1 | en_kotu | 25 | 125 | 29.6 | -0.052 | -0.129 | +0.030 | 22.4 | 0.5814 |
| N60_T3 | V1 | btc | 25 | 25 | 16.0 | -0.086 | -0.216 | -0.070 | 17.6 | 0.6514 |
| N60_T3 | V1 | en_iyi_hacimli | 23 | 115 | 14.8 | -0.148 | -0.369 | -0.207 | 17.2 | 0.8168 |
| N60_T3 | V2 | en_iyi | 25 | 125 | 33.6 | -0.040 | -0.057 | +0.097 | 7.2 | 0.5860 |
| N60_T3 | V2 | en_kotu | 25 | 125 | 31.2 | -0.060 | -0.084 | +0.072 | 18.9 | 0.5593 |
| N60_T3 | V2 | btc | 25 | 25 | 28.0 | -0.100 | -0.148 | +0.000 | 14.2 | 0.6286 |
| N60_T3 | V2 | en_iyi_hacimli | 23 | 115 | 32.2 | -0.075 | -0.157 | -0.003 | 7.5 | 0.7274 |
| N60_T3 | V3_1h | en_iyi | 25 | 125 | 47.2 |  | -0.310 | -0.159 | 16.3 | 0.7525 |
| N60_T3 | V3_1h | en_kotu | 25 | 125 | 37.6 |  | -0.024 | +0.128 | 23.6 | 0.5093 |
| N60_T3 | V3_1h | btc | 25 | 25 | 36.0 |  | -0.531 | -0.381 | 16.3 | 0.9711 |
| N60_T3 | V3_1h | en_iyi_hacimli | 23 | 115 | 46.1 |  | -0.310 | -0.160 | 15.7 | 0.7359 |
| N60_T3 | V3_4h | en_iyi | 25 | 125 | 44.0 |  | -0.565 | -0.412 | 21.2 | 0.8869 |
| N60_T3 | V3_4h | en_kotu | 25 | 125 | 42.4 |  | -0.124 | +0.033 | 25.1 | 0.5589 |
| N60_T3 | V3_4h | btc | 25 | 25 | 40.0 |  | -0.532 | -0.382 | 17.1 | 0.8989 |
| N60_T3 | V3_4h | en_iyi_hacimli | 23 | 115 | 47.8 |  | -0.396 | -0.243 | 16.2 | 0.7919 |

### Maliyet %0.30 (gidiş-dönüş komisyon + kayma)

| hücre | çıkış | grup | olay | işlem | kazanma % | net R | net % | coin getirisi % | MDD % | p₁ |
|---|---|---|---|---|---|---|---|---|---|---|
| N15_T1.5 | V1 | en_iyi | 81 | 405 | 18.3 | -0.127 | -0.318 | -0.014 | 33.9 | 0.9243 |
| N15_T1.5 | V1 | en_kotu | 81 | 405 | 29.1 | -0.044 | -0.111 | +0.195 | 33.7 | 0.6341 |
| N15_T1.5 | V1 | btc | 81 | 81 | 14.8 | -0.057 | -0.143 | +0.151 | 33.7 | 0.6873 |
| N15_T1.5 | V1 | en_iyi_hacimli | 70 | 350 | 15.1 | -0.206 | -0.515 | -0.213 | 44.1 | 0.9886 |
| N15_T1.5 | V2 | en_iyi | 81 | 405 | 35.3 | -0.413 | -0.245 | +0.056 | 21.8 | 0.9982 |
| N15_T1.5 | V2 | en_kotu | 81 | 405 | 38.3 | -0.105 | -0.117 | +0.184 | 25.4 | 0.7584 |
| N15_T1.5 | V2 | btc | 81 | 81 | 35.8 | -0.196 | -0.205 | +0.094 | 20.9 | 0.9371 |
| N15_T1.5 | V2 | en_iyi_hacimli | 70 | 350 | 36.3 | -0.382 | -0.226 | +0.075 | 18.1 | 0.9936 |
| N15_T1.5 | V3_1h | en_iyi | 81 | 405 | 45.9 |  | -0.343 | -0.043 | 34.1 | 0.9709 |
| N15_T1.5 | V3_1h | en_kotu | 81 | 405 | 47.4 |  | -0.023 | +0.277 | 31.6 | 0.5243 |
| N15_T1.5 | V3_1h | btc | 81 | 81 | 48.1 |  | -0.171 | +0.128 | 17.1 | 0.9314 |
| N15_T1.5 | V3_1h | en_iyi_hacimli | 70 | 350 | 44.9 |  | -0.322 | -0.022 | 28.8 | 0.9466 |
| N15_T1.5 | V3_4h | en_iyi | 81 | 405 | 46.7 |  | -0.286 | +0.014 | 32.2 | 0.8849 |
| N15_T1.5 | V3_4h | en_kotu | 81 | 405 | 51.6 |  | +0.049 | +0.353 | 34.3 | 0.4533 |
| N15_T1.5 | V3_4h | btc | 81 | 81 | 53.1 |  | -0.065 | +0.233 | 20.0 | 0.6266 |
| N15_T1.5 | V3_4h | en_iyi_hacimli | 70 | 350 | 46.0 |  | -0.343 | -0.043 | 32.6 | 0.9136 |
| N15_T3 | V1 | en_iyi | 6 | 30 | 13.3 | -0.285 | -0.713 | -0.401 | 9.3 | 0.7323 |
| N15_T3 | V1 | en_kotu | 6 | 30 | 26.7 | -0.319 | -0.798 | -0.500 | 11.2 | 0.7136 |
| N15_T3 | V1 | btc | 6 | 6 | 33.3 | +0.041 | +0.102 | +0.398 | 5.6 | 0.4743 |
| N15_T3 | V1 | en_iyi_hacimli | 6 | 30 | 13.3 | -0.285 | -0.713 | -0.401 | 9.3 | 0.7323 |
| N15_T3 | V2 | en_iyi | 6 | 30 | 33.3 | -0.220 | -0.655 | -0.348 | 5.2 | 0.8756 |
| N15_T3 | V2 | en_kotu | 6 | 30 | 23.3 | -0.436 | -0.956 | -0.657 | 10.2 | 0.7863 |
| N15_T3 | V2 | btc | 6 | 6 | 16.7 | -0.689 | -1.114 | -0.814 | 7.6 | 0.8919 |
| N15_T3 | V2 | en_iyi_hacimli | 6 | 30 | 33.3 | -0.220 | -0.655 | -0.348 | 5.2 | 0.8756 |
| N15_T3 | V3_1h | en_iyi | 6 | 30 | 33.3 |  | -1.132 | -0.832 | 8.0 | 0.8618 |
| N15_T3 | V3_1h | en_kotu | 6 | 30 | 16.7 |  | -0.508 | -0.208 | 13.5 | 0.5731 |
| N15_T3 | V3_1h | btc | 6 | 6 | 0.0 |  | -1.777 | -1.477 | 10.7 | 0.9993 |
| N15_T3 | V3_1h | en_iyi_hacimli | 6 | 30 | 33.3 |  | -1.132 | -0.832 | 8.0 | 0.8618 |
| N15_T3 | V3_4h | en_iyi | 6 | 30 | 40.0 |  | -1.514 | -1.203 | 10.1 | 0.8462 |
| N15_T3 | V3_4h | en_kotu | 6 | 30 | 33.3 |  | -0.396 | -0.086 | 9.8 | 0.5681 |
| N15_T3 | V3_4h | btc | 6 | 6 | 16.7 |  | -1.355 | -1.057 | 9.8 | 0.8837 |
| N15_T3 | V3_4h | en_iyi_hacimli | 6 | 30 | 40.0 |  | -1.514 | -1.203 | 10.1 | 0.8462 |
| N60_T1.5 | V1 | en_iyi | 202 | 1010 | 16.5 | -0.076 | -0.190 | +0.112 | 53.3 | 0.9212 |
| N60_T1.5 | V1 | en_kotu | 202 | 1010 | 28.9 | -0.010 | -0.025 | +0.280 | 48.8 | 0.5493 |
| N60_T1.5 | V1 | btc | 202 | 202 | 13.9 | +0.043 | +0.109 | +0.402 | 29.2 | 0.2717 |
| N60_T1.5 | V1 | en_iyi_hacimli | 137 | 685 | 14.6 | -0.091 | -0.228 | +0.072 | 45.0 | 0.9325 |
| N60_T1.5 | V2 | en_iyi | 202 | 1010 | 36.1 | -0.392 | -0.222 | +0.079 | 45.5 | 1.0000 |
| N60_T1.5 | V2 | en_kotu | 202 | 1010 | 37.6 | -0.141 | -0.158 | +0.143 | 43.1 | 0.9425 |
| N60_T1.5 | V2 | btc | 202 | 202 | 37.1 | -0.175 | -0.156 | +0.142 | 37.4 | 0.9712 |
| N60_T1.5 | V2 | en_iyi_hacimli | 137 | 685 | 36.5 | -0.373 | -0.204 | +0.096 | 29.4 | 0.9996 |
| N60_T1.5 | V3_1h | en_iyi | 202 | 1010 | 45.7 |  | -0.340 | -0.040 | 69.4 | 1.0000 |
| N60_T1.5 | V3_1h | en_kotu | 202 | 1010 | 47.3 |  | -0.341 | -0.040 | 70.7 | 0.9965 |
| N60_T1.5 | V3_1h | btc | 202 | 202 | 47.5 |  | -0.297 | +0.002 | 62.3 | 1.0000 |
| N60_T1.5 | V3_1h | en_iyi_hacimli | 137 | 685 | 44.7 |  | -0.352 | -0.052 | 49.0 | 1.0000 |
| N60_T1.5 | V3_4h | en_iyi | 202 | 1010 | 46.5 |  | -0.283 | +0.017 | 58.4 | 0.9919 |
| N60_T1.5 | V3_4h | en_kotu | 202 | 1010 | 47.8 |  | -0.306 | -0.004 | 68.3 | 0.9381 |
| N60_T1.5 | V3_4h | btc | 202 | 202 | 49.0 |  | -0.170 | +0.128 | 43.0 | 0.9406 |
| N60_T1.5 | V3_4h | en_iyi_hacimli | 137 | 685 | 47.6 |  | -0.275 | +0.024 | 41.3 | 0.9749 |
| N60_T3 | V1 | en_iyi | 25 | 125 | 16.8 | -0.183 | -0.458 | -0.147 | 19.6 | 0.8629 |
| N60_T3 | V1 | en_kotu | 25 | 125 | 29.6 | -0.112 | -0.279 | +0.030 | 24.2 | 0.6715 |
| N60_T3 | V1 | btc | 25 | 25 | 16.0 | -0.146 | -0.366 | -0.070 | 18.9 | 0.7446 |
| N60_T3 | V1 | en_iyi_hacimli | 23 | 115 | 14.8 | -0.208 | -0.519 | -0.207 | 20.1 | 0.8960 |
| N60_T3 | V2 | en_iyi | 25 | 125 | 33.6 | -0.177 | -0.207 | +0.097 | 8.7 | 0.7825 |
| N60_T3 | V2 | en_kotu | 25 | 125 | 31.2 | -0.128 | -0.234 | +0.072 | 20.7 | 0.6604 |
| N60_T3 | V2 | btc | 25 | 25 | 28.0 | -0.193 | -0.298 | +0.000 | 16.9 | 0.7445 |
| N60_T3 | V2 | en_iyi_hacimli | 23 | 115 | 32.2 | -0.212 | -0.307 | -0.003 | 9.8 | 0.8786 |
| N60_T3 | V3_1h | en_iyi | 25 | 125 | 47.2 |  | -0.460 | -0.159 | 19.0 | 0.8430 |
| N60_T3 | V3_1h | en_kotu | 25 | 125 | 37.6 |  | -0.174 | +0.128 | 26.4 | 0.5677 |
| N60_T3 | V3_1h | btc | 25 | 25 | 36.0 |  | -0.681 | -0.381 | 19.5 | 0.9913 |
| N60_T3 | V3_1h | en_iyi_hacimli | 23 | 115 | 46.1 |  | -0.460 | -0.160 | 18.1 | 0.8239 |
| N60_T3 | V3_4h | en_iyi | 25 | 125 | 44.0 |  | -0.715 | -0.412 | 23.5 | 0.9355 |
| N60_T3 | V3_4h | en_kotu | 25 | 125 | 42.4 |  | -0.274 | +0.033 | 28.0 | 0.6284 |
| N60_T3 | V3_4h | btc | 25 | 25 | 40.0 |  | -0.682 | -0.382 | 19.0 | 0.9471 |
| N60_T3 | V3_4h | en_iyi_hacimli | 23 | 115 | 47.8 |  | -0.546 | -0.243 | 18.2 | 0.8672 |

### Dört karşılaştırma (aynı tetik anları; fark = en iyi 5 − karşılaştırma, net %, maliyet %0.15)

| hücre | çıkış | rastgele (fark / p₁) | BTC short (fark / p₁) | en kötü 5 (fark / p₁) | hacim şartlı vs rastgele (olay, fark / p₁) |
|---|---|---|---|---|---|
| N15_T1.5 | V1 | +0.309 / 0.1853 | -0.174 / 0.8064 | -0.207 / 0.8646 | 70: -0.229 / 0.8372 |
| N15_T1.5 | V2 | +0.035 / 0.3432 | -0.040 / 0.6416 | -0.128 / 0.8955 | 70: +0.064 / 0.2452 |
| N15_T1.5 | V3_1h | -0.040 / 0.5887 | -0.171 / 0.9013 | -0.320 / 0.9099 | 70: -0.006 / 0.5117 |
| N15_T1.5 | V3_4h | +0.035 / 0.4416 | -0.221 / 0.9444 | -0.335 / 0.9114 | 70: -0.025 / 0.5401 |
| N15_T3 | V1 | -0.119 / 0.5435 | -0.815 / 0.7182 | +0.085 / 0.3812 | 6: -0.119 / 0.5435 |
| N15_T3 | V2 | -0.648 / 0.8920 | +0.460 / 0.1300 | +0.301 / 0.3290 | 6: -0.648 / 0.8920 |
| N15_T3 | V3_1h | -0.866 / 0.8241 | +0.645 / 0.2595 | -0.624 / 0.6199 | 6: -0.866 / 0.8241 |
| N15_T3 | V3_4h | -1.182 / 0.8117 | -0.158 / 0.5719 | -1.117 / 0.7979 | 6: -1.182 / 0.8117 |
| N60_T1.5 | V1 | +0.255 / 0.0773 | -0.299 / 0.9933 | -0.165 / 0.9084 | 137: +0.267 / 0.1153 |
| N60_T1.5 | V2 | +0.078 / 0.0624 | -0.066 / 0.8541 | -0.064 / 0.8403 | 137: +0.092 / 0.0708 |
| N60_T1.5 | V3_1h | -0.056 / 0.7747 | -0.042 / 0.8256 | +0.001 / 0.4925 | 137: -0.073 / 0.8009 |
| N60_T1.5 | V3_4h | +0.041 / 0.3648 | -0.113 / 0.9454 | +0.023 / 0.4244 | 137: +0.035 / 0.4036 |
| N60_T3 | V1 | -0.388 / 0.8197 | -0.093 / 0.5939 | -0.180 / 0.6758 | 23: -0.451 / 0.8608 |
| N60_T3 | V2 | +0.131 / 0.3131 | +0.091 / 0.3960 | +0.027 / 0.4708 | 23: +0.035 / 0.4481 |
| N60_T3 | V3_1h | -0.111 / 0.5979 | +0.222 / 0.2912 | -0.286 / 0.6671 | 23: -0.110 / 0.5897 |
| N60_T3 | V3_4h | -0.341 / 0.7708 | -0.033 / 0.5402 | -0.441 / 0.7800 | 23: -0.167 / 0.6351 |

- Rastgele: aynı 5 coinde, ikinci yarıda rastgele 5 dakika, aynı çıkış kuralları ve aynı hedef/stop mesafeleri (V2'de o olayın mesafeleri). Rastgele tarafın SE'si güne göre kümelenmiş.
- BTC ve en kötü 5: olay bazında eşleştirilmiş fark (olay başına ortalama), t-testi.
- Hacim şartı (A'da donduruldu): tetikten önceki 15 dk BTC hacmi ≥ 3× önceki 24 saatin 15 dk ortalaması. İkinci yarıda tetiklerin %75'i bu şartı sağlıyor.

Rastgele kontrolün kendisi (net %, kazanma %): N15_T1.5 V1 -0.477 / 11.1; N15_T1.5 V2 -0.130 / 30.7; N15_T1.5 V3_1h -0.153 / 46.0; N15_T1.5 V3_4h -0.171 / 46.5; N15_T3 V1 -0.443 / 11.4; N15_T3 V2 +0.144 / 30.7; N15_T3 V3_1h -0.116 / 48.7; N15_T3 V3_4h -0.182 / 46.0; N60_T1.5 V1 -0.295 / 11.8; N60_T1.5 V2 -0.150 / 30.0; N60_T1.5 V3_1h -0.134 / 46.9; N60_T1.5 V3_4h -0.174 / 45.5; N60_T3 V1 +0.080 / 14.2; N60_T3 V2 -0.189 / 23.4; N60_T3 V3_1h -0.199 / 46.9; N60_T3 V3_4h -0.224 / 44.0.

## 4. Çoklu karşılaştırma

Bölüm A: 6 test (hacim patlaması yönü: 3 pencere × 2 eşik). Bölüm B: 4 hücre × 4 çıkış × 8 p-değeri (en iyi / en kötü / BTC / hacimli en iyi > 0; rastgele / BTC / en kötü / hacimli-rastgele karşılaştırmaları) = 128. Maliyet senaryoları ayrı sayılmadı (önceki görevlerle aynı). Önceki toplam 223; **yeni toplam 357, Bonferroni p < 0.000140.** Eşiği geçen: 0. Nominal p₁<0.05: 1/134.

## 5. Grafikler

`g6/ornek_olay_1.png` … `_3.png`: ikinci yarının en derin üç N=60/T=%3 tetiği (seçim kuralı önceden: en büyük BTC düşüşü). BTC ve listenin ilk 3 takipçisi aynı eksende, dakikalık, tetik anı işaretli.

## 6. Sonraki test (çalıştırılmadı)

- Tetikten sonra geri tepme (ortalamada coinler tetikten sonra yükseliyor): long yönlü 'aşırı düşüş geri tepmesi' ayrı, önceden kayıtlı bir hipotez olarak yeni veride.
- Gecikme dakikanın altında olabilir: saniyelik/aggTrades verisiyle (bu görevde 1 dk) ölçmek.
- Hacim şartını düşüş penceresinden ÖNCEKİ pencereye bağlamak (şu anki şart düşüşün kendisini ölçüyor).
- Takipçi sıralamasını beta'ya göre değil, beta'dan arındırılmış artık getiriye göre yapmak.

## Yeniden üretim
```
python3 gorev6_universe.py   # evren (g6/evren.json)
python3 gorev6_data.py       # 1m veri + funding, manifest
python3 gorev6.py a          # ilk yarı → g6/a_*, g6/takipciler.json (commit'lenip dondurulur)
python3 gorev6.py b          # ikinci yarı (dondurma kontrolü)
python3 gorev6.py grafik; python3 gorev6.py rapor
```
