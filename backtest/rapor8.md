# Görev 8: Zayıf coin short neden rastgeleden kötü? (KEŞİF)

**Statü:**
- Bu görev bir keşif çalışmasıdır. Kullanılan veri, Test A'da zaten kullanılmış olan veridir: 11 majör hariç, 2021-01 – 2026-11.
- Buradaki hiçbir sonuç karar vermez. Sonuçlar yalnızca yeni bir ön kayıt için aday üretir.
- Zayıf-5 seçimi, trend şartı ve evren ön kayıttakiyle aynıdır (`c7aa841`, yorumlar `8a0f08e`).

**Kontrol grubu ve veri:**
- "Rastgele-5" kontrol grubu, Test A'daki K1 ile aynı yöntemle kuruldu: aynı günün evreninden rastgele 5 coin, aynı trend şartı, aynı 72 saatlik üst üste binme kuralı.
- Bu yöntemle 20 bağımsız defter kuruldu, toplam 91.672 işlem. Seed 8080.
- Ayrıca "rastgele an" grubu var: evrenden rastgele bir coin, günün rastgele bir saatinde. 20.000 örnek.
- p değerleri gün bazındadır. Her gün tek gözlem sayılır; zayıf-5 ve rastgele için günlük ortalamaların farkına eşli t-testi uygulandı.
- Kod: `gorev8.py`. Bölüm 3'ün 15 dakikalık verisi `gorev8_data.py` ile indirildi; sha256 değerleri `data/MANIFEST_gorev8.csv` dosyasında.

## 1. Ayrıştırma: kayıp nereden geliyor?

### Kazanç ve kaybın bileşenleri (işlem başına, fiyatın yüzdesi olarak)

| | Zayıf-5 | Rastgele-5 | Fark |
|---|---|---|---|
| Brüt fiyat hareketi (short yönünde) | +0.075 | +0.084 | -0.009 |
| Funding | **-0.148** | -0.056 | **-0.092** |
| Komisyon (%0,15) | −0,150 | −0,150 | 0 |
| **Net** | **-0.224** | -0.122 | -0.101 |

**Fiyat hareketi iki grupta neredeyse aynı. Aradaki farkın tamamına yakınını funding oluşturuyor.**

### Funding

| | Zayıf-5 | Rastgele-5 |
|---|---|---|
| İşlem başı funding: ortalama | -0.148% | -0.056% |
| İşlem başı funding: ortanca | +0.051% | +0.035% |
| %1 dilimi (en kötü %1) | -5.60% | -2.15% |
| %10 dilimi | -0.32% | -0.19% |
| %90 dilimi | +0.21% | +0.09% |
| Funding aralığı 8 saatten kısa olan (4s, 2s, 1s) coinlerin payı | **37.2%** | 27.0% |
| Bu coinlerde ortalama funding | **-0.446%** | -0.225% |
| 8 saatlik coinlerde ortalama funding | +0.028% | +0.006% |
| Aralık dağılımı (saat: işlem) | 8.0: 2825, 4.0: 1566, 1.0: 129, 2.0: 5, 955.0: 1 | 8.0: 66221, 4.0: 23621, 1.0: 1075, 2.0: 35, 955.0: 2, 5.0: 2 |

- Binance sert hareket eden coinlerde funding aralığını kısaltıyor (8 saatten 4 ya da 1 saate). Zayıf coinler bu gruba daha sık düşüyor.
- O coinlerde short'çu 72 saatte ortalama %0,45 funding ödüyor. Ortanca funding artı; bu kalem ortalamayı, kalabalık short pozisyonlarındaki birkaç uç ödeme bozuyor.
- (955 saatlik "aralık", funding verisinin boşluğundan kaynaklanıyor; 3 işlemi etkiliyor.)
- **Kontrol (sonraki test fikri, burada iki test olarak sayıldı):** Funding aralığı 8 saat olan coinlerle sınırlanırsa sorun çözülmüyor.

  | Grup | İşlem | Brüt | Net | Rastgele net | Fark | p |
  |---|---|---|---|---|---|---|
  | Zayıf-5, sadece 8 saatlik coinler | 2.826 | −0,222% | −0,343% | −0,094% | −0,24 (günlük) | 0,14 |
  | Zayıf-5, kısa aralıklı coinler | 1.700 | +0,533% | −0,063% | −0,208% | | 0,95 |

  Kısa aralıklı coinlerde fiyat hareketi lehte, ama artının tamamını funding götürüyor.

### Girişten sonraki 72 saatlik yol (short yönünde kümülatif %, maliyetsiz, stop yok)

| Saat | Zayıf-5 ort. | Rastgele-5 ort. | Fark (gün bazında) | p | Ortanca (zayıf / rastgele) | %10 dilimi | %90 dilimi |
|---|---|---|---|---|---|---|---|
| 1 | +0.045 | +0.034 | -0.000 | 0.99 | +0.04 / +0.02 | -1.9 / -1.5 | +2.0 / +1.6 |
| 3 | +0.106 | +0.113 | +0.023 | 0.58 | +0.10 / +0.03 | -2.8 / -2.3 | +3.2 / +2.7 |
| 6 | +0.116 | +0.061 | +0.054 | 0.37 | +0.08 / +0.00 | -3.7 / -3.1 | +4.1 / +3.3 |
| 12 | +0.062 | +0.026 | -0.005 | 0.96 | +0.14 / +0.00 | -5.3 / -4.4 | +5.6 / +4.6 |
| 24 | +0.030 | +0.053 | -0.004 | 0.97 | +0.21 / +0.11 | -7.9 / -6.8 | +8.3 / +7.1 |
| 48 | +0.116 | +0.073 | -0.058 | 0.77 | +0.71 / +0.26 | -11.1 / -9.6 | +11.4 / +9.9 |
| 72 | +0.246 | +0.103 | -0.088 | 0.70 | +0.91 / +0.50 | -13.3 / -11.5 | +13.9 / +11.9 |

- **İlk saatlerde yukarı tepki yok.** Zayıf coinlerin ortalama yolu ilk 6 saatte hafif short lehine ve rastgeleyle aynı.
- Ortalama yolun en düşük noktası 24. saatte ve +0.030%. Hiçbir saatte anlamlı fark yok.
- **Ortalamayı uç squeeze'ler bozuyor.** Zayıf-5'in brüt ortancası +0.63%, rastgelede +0.15%. Uç %1'ler kırpılınca ortalama zayıf-5'te +0.191%, rastgelede +0.084%.
- Ama en kötü %1'lik işlemlerin ortalaması zayıf-5'te **-63.6%**, rastgelede -40.2%. Dağılımın iki kuyruğu da daha kalın (%10 ve %90 dilimleri daha geniş).
- **Erken stoplar az.** İlk 6 saatte stop olan işlemler zayıf-5'te stopların %3.4'ü (tüm işlemlerin %0.72'si). Rastgelede %2.1 (%0.45). Stop oranı zayıf-5'te %21.0, rastgelede %21.6.

## 2. Simetrik yön testi (stoptan bağımsız)

- Her sinyalde girişten sonra hangi bariyere önce değildiği ölçüldü.
- 1 saatlik mumlar kullanıldı. Aynı mumda iki bariyere birden değilirse sonuç "belirsiz" sayıldı.
- ATR, ATR(14, 1h) ile giriş anında hesaplandı.
- Hücrelerde üç oran var: **zayıf-5 / rastgele-5 / rastgele an**, yüzde olarak.

| Bariyer | Süre | Önce aşağı | Önce yukarı | Hiçbiri | Belirsiz | Önce aşağı, zayıf−rastgele5 | Önce yukarı, zayıf−rastgele5 | Karar verilenlerde aşağı payı (zayıf / rastgele5) |
|---|---|---|---|---|---|---|---|---|
| ±1ATR | 24s | 51.9 / 51.6 / 50.7 | 46.4 / 46.9 / 48.0 | 1.0 / 0.8 / 0.5 | 0.7 / 0.8 / 0.8 | +0.56 (p 0.411) | -0.47 (p 0.481) | 52.8 / 52.4 |
| ±1ATR | 72s | 52.1 / 51.8 / 50.8 | 46.7 / 47.1 / 48.2 | 0.5 / 0.3 / 0.2 | 0.7 / 0.8 / 0.8 | +0.58 (p 0.396) | -0.38 (p 0.571) | 52.8 / 52.4 |
| ±2ATR | 24s | 44.7 / 45.2 / 44.4 | 40.9 / 40.2 / 41.7 | 14.3 / 14.5 / 13.7 | 0.2 / 0.1 / 0.2 | -1.37 (p 0.028) | +0.58 (p 0.379) | 52.2 / 52.9 |
| ±2ATR | 72s | 51.4 / 52.0 / 51.3 | 46.3 / 46.5 / 47.4 | 2.1 / 1.4 / 1.2 | 0.2 / 0.1 / 0.2 | -0.71 (p 0.282) | +0.18 (p 0.784) | 52.6 / 52.8 |
| ±2% | 24s | 49.6 / 49.2 / 48.6 | 45.0 / 43.9 / 45.9 | 2.4 / 5.0 / 3.8 | 3.0 / 1.9 / 1.7 | -0.11 (p 0.870) | +1.28 (p 0.055) | 52.4 / 52.9 |
| ±2% | 72s | 50.6 / 51.4 / 50.3 | 45.8 / 45.9 / 47.5 | 0.5 / 0.8 / 0.5 | 3.0 / 1.9 / 1.7 | -1.02 (p 0.125) | +0.21 (p 0.746) | 52.5 / 52.8 |
| ±5% | 24s | 37.5 / 32.4 / 33.0 | 34.1 / 28.3 / 31.1 | 27.8 / 39.2 / 35.7 | 0.6 / 0.2 / 0.2 | +5.33 (p 0.000) | +5.36 (p 0.000) | 52.4 / 53.4 |
| ±5% | 72s | 49.0 / 47.4 / 47.4 | 44.8 / 41.8 / 43.4 | 5.6 / 10.6 / 9.1 | 0.6 / 0.2 / 0.2 | +1.91 (p 0.005) | +2.68 (p 0.000) | 52.2 / 53.1 |

- **ATR cinsinden yön farkı yok.** ±1 ATR'de "önce aşağı" zayıf-5'te %51,9, rastgelede %51,6 (p 0,41). "Önce yukarı" da aynı.
- **Yüzde bariyerlerde fark oynaklıktan geliyor, yönden değil.** Zayıf coinler daha oynak olduğu için ±%5 bariyerlerine iki yönde de daha sık değiyor (24 saatte "hiçbiri" %27,8'e karşı %39,2). Karar verilen işlemlerde aşağı payı ise iki grupta da yaklaşık %52–53.
- Yorum sorusunun cevabı: **Zayıf coinlerde "önce yukarı" oranı rastgeleden yüksek değil.** Kısa vadeli bir geri dönüş etkisi görünmüyor.
- Zayıf coinler rastgele coinlerden daha çok düşmüyor ya da daha çok yükselmiyor. Sadece daha oynaklar ve daha pahalı funding ödüyorlar.

## 3. Hızlı varyant (funding'e girmeden kapanan, 15m)

**Kurallar:**
- Giriş: 00:00 UTC'deki 15m mumun açılışı. Zayıf-5 ve trend şartı aynı.
- Pozisyonlar aynı gün kapandığı için 72 saatlik üst üste binme kuralı hiç devreye girmiyor.
- Çıkış: Bir sonraki funding'den en az 5 dakika önce. 15m mumlarla bu, son kullanılabilir mumun kapanışı demek: 8 saatlik coinde 07:45, 1 saatlik coinde 00:45.
- Funding'e 30 dakikadan az kalmış işlem sayısı: 0.
- Veri koruması: H3 ve H4'te ATR fiyatın %0,05'inden küçükse işlem atıldı. Bunlar donmuş fiyat dönemleri (FTT, SRM, COCOS gibi delist öncesi): H3_rastgele5 253, H3_zayif5 33, H4_rastgele5 209, H4_zayif5 20.
- Rastgele-5: aynı günler, aynı kurallar, 20 defter.

| Varyant | Komisyon % | n | Gün | Kazanma % | Net % | Rastgele net % | Fark (günlük, p) | 1. yarı / 2. yarı net % | Net R | Rastgele net R | Fark R (p) | Komisyon (R) | 1. yarı / 2. yarı R | Funding'e denk gelen | Ort. tutma (dk) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | 0.10 | 8919 | 2053 | 48.8 | -0.068 | -0.066 | +0.001 (p 0.948) | -0.067 / -0.069 | – | – | – | – | – | 0 | 60 |
| H1 | 0.15 | 8919 | 2053 | 47.5 | -0.118 | -0.116 | +0.001 (p 0.948) | -0.117 / -0.119 | – | – | – | – | – | 0 | 60 |
| H2 | 0.10 | 8919 | 2053 | 49.6 | +0.003 | +0.004 | +0.021 (p 0.491) | +0.053 / -0.044 | – | – | – | – | – | 0 | 228 |
| H2 | 0.15 | 8919 | 2053 | 48.7 | -0.047 | -0.046 | +0.021 (p 0.491) | +0.003 / -0.094 | – | – | – | – | – | 0 | 228 |
| H3 | 0.10 | 8886 | 2049 | 33.8 | -0.045 | -0.079 | +0.035 (p 0.023) | -0.063 / -0.029 | -0.050 | -0.111 | +0.070 (p 3.4e-08) | 0.124 | -0.052 / -0.048 | 0 | 66 |
| H3 | 0.15 | 8886 | 2049 | 33.8 | -0.095 | -0.129 | +0.035 (p 0.023) | -0.113 / -0.079 | -0.111 | -0.186 | +0.083 (p 5.1e-11) | 0.185 | -0.119 / -0.104 | 0 | 66 |
| H4 | 0.10 | 8899 | 2049 | 17.5 | -0.068 | -0.070 | +0.005 (p 0.855) | -0.017 / -0.117 | -0.031 | -0.042 | +0.019 (p 4.9e-02) | 0.055 | -0.016 / -0.045 | 0 | 213 |
| H4 | 0.15 | 8899 | 2049 | 17.5 | -0.118 | -0.120 | +0.005 (p 0.855) | -0.067 / -0.167 | -0.058 | -0.076 | +0.025 (p 9.5e-03) | 0.082 | -0.046 / -0.070 | 0 | 213 |

- Varyantlar: H1 1 saat tut, H2 4 saat tut, H3 hedef 2R / stop 1R (R = ATR 15m), H4 hedef 2R / stop 1R (R = ATR 1h). Hepsi funding kuralıyla sınırlı.
- **Funding'e denk gelen işlem sayısı 0.** Funding kuralı çalışıyor.
- **Hiçbir varyant komisyon sonrası artı değil.** H2 %0,10 komisyonla yaklaşık sıfır (+0,003%), %0,15 ile eksi.
- **H3'teki R farkı büyük ölçüde mekanik. Bu, "bulduk" anlamına gelmez.**
  - H3 net R'da zayıf-5 rastgeleden iyi görünüyor: −0,050R'a karşı −0,111R, p yaklaşık 3·10⁻⁸. Bu p, Bonferroni eşiğini geçiyor.
  - Ama farkın büyük kısmı komisyonun R cinsinden payından geliyor. Zayıf coinler daha oynak olduğu için 1 ATR fiyatın daha büyük bir yüzdesi; aynı %0,10 komisyon daha küçük bir R'a denk geliyor (0,124R'a karşı 0,150R, fark −0,027R).
  - Maliyetsiz brüt R farkı +0,043R, p 0,0007. Bu, Bonferroni eşiğini (0,000114) **geçmiyor**. Hedefe ulaşma oranı da neredeyse aynı (%33,8'e karşı %33,1).
  - Brüt +0,074R, %0,10 komisyonda bile 0,124R'lık maliyetin altında kalıyor.

## 4. Örnek grafikler

- `g8/ornekler/`: Bölüm 2'deki ±1 ATR / 24 saat sınıflarının her birinden 5'er grafik.
- 15m mumlar, giriş çizgisi, ±1 ve ±2 ATR(1h) bariyerleri, mor dikey çizgiler funding zamanları. Coin ve tarih görünüyor.
- Sınıflar 1h mumlarla belirlendi. 15m grafikte "belirsiz" bir sinyalin hangi yöne önce gittiği görülebilir; ölçüm 1h çözünürlükte olduğu için bunlar belirsiz sayıldı.
- Kör etiketleme seti yalnızca 11 majörden oluşuyor ve Test A evreninde majör yok. Çakışma kontrolü kodda da yapıldı: 0 çakışma.

- [01_once_asagi_DYDXUSDT_20240106](g8/ornekler/01_once_asagi_DYDXUSDT_20240106.png)
- [02_once_asagi_ESPORTSUSDT_20261109](g8/ornekler/02_once_asagi_ESPORTSUSDT_20261109.png)
- [03_once_asagi_LSKUSDT_20261009](g8/ornekler/03_once_asagi_LSKUSDT_20261009.png)
- [04_once_asagi_SIRENUSDT_20260515](g8/ornekler/04_once_asagi_SIRENUSDT_20260515.png)
- [05_once_asagi_GMTUSDT_20230103](g8/ornekler/05_once_asagi_GMTUSDT_20230103.png)
- [06_once_yukari_JASMYUSDT_20221018](g8/ornekler/06_once_yukari_JASMYUSDT_20221018.png)
- [07_once_yukari_UNFIUSDT_20220722](g8/ornekler/07_once_yukari_UNFIUSDT_20220722.png)
- [08_once_yukari_XLMUSDT_20230807](g8/ornekler/08_once_yukari_XLMUSDT_20230807.png)
- [09_once_yukari_CHZUSDT_20240609](g8/ornekler/09_once_yukari_CHZUSDT_20240609.png)
- [10_once_yukari_STORJUSDT_20210505](g8/ornekler/10_once_yukari_STORJUSDT_20210505.png)
- [11_hicbiri_FARTCOINUSDT_20251011](g8/ornekler/11_hicbiri_FARTCOINUSDT_20251011.png)
- [12_hicbiri_HUSDT_20260627](g8/ornekler/12_hicbiri_HUSDT_20260627.png)
- [13_hicbiri_HUSDT_20260610](g8/ornekler/13_hicbiri_HUSDT_20260610.png)
- [14_hicbiri_BAKEUSDT_20251006](g8/ornekler/14_hicbiri_BAKEUSDT_20251006.png)
- [15_hicbiri_TUTUSDT_20260830](g8/ornekler/15_hicbiri_TUTUSDT_20260830.png)
- [16_belirsiz_XEMUSDT_20240818](g8/ornekler/16_belirsiz_XEMUSDT_20240818.png)
- [17_belirsiz_FETUSDT_20240812](g8/ornekler/17_belirsiz_FETUSDT_20240812.png)
- [18_belirsiz_UXLINKUSDT_20250107](g8/ornekler/18_belirsiz_UXLINKUSDT_20250107.png)
- [19_belirsiz_RVNUSDT_20250620](g8/ornekler/19_belirsiz_RVNUSDT_20250620.png)
- [20_belirsiz_TONUSDT_20250808](g8/ornekler/20_belirsiz_TONUSDT_20250808.png)

## Test sayacı

Görev 8, 29 karşılaştırma ekliyor:
- Bölüm 1: 7 yol farkı + 2 funding aralığı karşılaştırması.
- Bölüm 2: 4 bariyer × 2 süre × 2 yön sınıfı = 16 karşılaştırma (rastgele-5'e karşı).
- Bölüm 3: 4 varyant.

Görev 7 E6 da 6 test ekledi. Kümülatif toplam: 402 + 29 + 6 = **437**. Bonferroni eşiği 0,05/437 ≈ **0,000114**.
- Bu eşiği geçen tek sonuç H3 net R farkı. Yukarıda açıklandığı gibi bu fark büyük ölçüde mekanik (komisyonun R cinsinden payı); maliyetsiz kısmı eşiği geçmiyor.

## Düz Türkçe özet

1. **Kayıp fiyattan değil, funding'den geliyor.** Zayıf coinlerde short'un fiyat kazancı rastgele coinlerle neredeyse aynı (+0,07%'ye karşı +0,08%). Ama zayıf coinlerde işlem başına üç kat funding ödeniyor (−0,15%'e karşı −0,06%). Bunun çoğu, Binance'in funding aralığını 4 ya da 1 saate kısalttığı coinlerden geliyor.
2. **Zayıf coinler önce yukarı tepki vermiyor.** ATR cinsinden "önce aşağı / önce yukarı" oranları rastgeleyle aynı. Zayıf coinler sadece daha oynak: iki yöne de daha sert gidiyorlar ve uçtaki squeeze'ler (en kötü %1'in ortalaması −64%) ortalamayı aşağı çekiyor.
3. **Funding'i kısa aralıklı coinleri çıkarmak sorunu çözmüyor.** Geriye kalan 8 saatlik zayıf coinlerde fiyat hareketi de aleyhte.
4. **Funding'e girmeden kapanan hızlı varyantların (H1–H4) hiçbiri komisyon sonrası artı değil.** H3'ün (15m ATR, 2R/1R) maliyetsiz hali hafif artı (+0,07R). Komisyon ise 0,12–0,19R ve bunu siliyor. Rastgeleye karşı görünen R avantajı büyük ölçüde mekanik: oynak coinde komisyon daha küçük bir R'a denk geliyor.
5. **Bu fikrin bu haliyle yaşaması zor.** Zayıflık sırası yön bilgisi taşımıyor. Avantaj da maliyet de oynaklıktan ve funding'den geliyor.

**Yeni ön kayda aday var mı?** Güçlü aday yok. Tek zayıf aday şu: "Zayıf-5 + 4h düşüş trendi, 00:00 UTC'de short, hedef 2R / stop 1R (R = ATR(14, 15m)), bir sonraki funding'den 5 dakika önce kapan." Bu kural ancak gidiş-dönüş maliyeti yaklaşık %0,04 olursa (sadece maker emir) artıya geçebilir. Bu yüzden yeni veride, gerçekçi bir maker dolum varsayımıyla ön kayıt yapılmadan denenmemeli.
