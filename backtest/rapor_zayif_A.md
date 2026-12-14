# Zayıf coin short: Test A raporu

- Ön kayıt: `zayif-coin-onkayit.md`, commit `c7aa841`. Belge değiştirilmedi.
- Kural yorumları, kod ve coin olmayan listesi: commit `8a0f08e`. Bunlar Test A çalıştırılmadan önce commit'lendi. Yorumların tamamı `zayif-yorumlar.md` dosyasında.
- Veri:
  - data.binance.vision'daki 930 USDT-M perpetual sembolün 1h kline ve funding verisi, 2020-07 – 2026-11.
  - Delist edilmiş coinler dahil: LUNA, FTT, SRM, ANT, TOMO, BZRX vb.
  - Dosyaların sha256 değerleri `data/MANIFEST_zayif.csv` dosyasında.
- Test A evreni:
  - Her gün hacme göre ilk 60 coin alındı, sonra 11 majör çıkarıldı. Günde 49–52 coin kaldı.
  - 2.157 sinyal günü (2021-01-01 – 2026-11-27). En az bir gün evrene giren coin sayısı 452.
- Seed 20261214, K1 1.000 tekrar.

## Karar

**Kriter GEÇMEDİ. Ön kayda göre fikir kapanır.**

| | Değer |
|---|---|
| Zayıf-5 günlük ortalama net (%0,15 komisyon) | **-0.169%** (şart: > 0) |
| K1 (rastgele 5, aynı trend şartı) günlük ortalama | +0.000% |
| Fark (zayıf-5 − K1), 1927 gün | **-0.169%** |
| Tek yönlü t-testi p (şart: < 0,05) | **0.82** (t = -0.92) |
| Bilgi için: Newey-West gecikme 3 ile p | 0.84 |

İki şart da sağlanmadı:
- Zayıf coin short'ları, aynı günlerde rastgele seçilen ve aynı trend şartını sağlayan coinlerin short'larından daha **kötü** çıktı.
- Zayıf coin short'ları komisyon ve funding sonrasında eksi.

## Karşılaştırma tablosu (komisyon %0,15; "net %0,10" sütunu diğer komisyon senaryosu)

Getiriler, işlem başına coin fiyatının yüzdesi olarak verilmiştir. Equity, işlem başına %1 risk ile bileşik hesaplanmıştır.

| Defter | İşlem | Gün | Net % (komisyon %0,10) | Net % (komisyon %0,15) | Kazanma % | Ort. tutma (saat) | Stop % | Brüt % | Funding % | Equity sonu | MDD % | En uzun kayıp serisi | Zayıf-5 − bu defter (günlük) | p (zayıf-5 daha iyi) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Zayıf-5 (ana)** | 4565 | 1927 | -0.174 | -0.224 | 52.1 | 65 | 21.0 | +0.075 | -0.148 | 0.80 | -62 | 20 |  |  |
| K1 rastgele 5 (1.000 tekrar) | – | – | +0.050 (günlük) | +0.000 (günlük) | | | | | | | | | -0.169 | 0.82 |
| K2 en güçlü 5 | 618 | 399 | -1.707 | -1.757 | 42.6 | 64 | 22.5 | -1.451 | -0.157 | 0.45 | -56 | 11 | -0.322 | 0.67 |
| K3 BTC short | 1927 | 1927 | -0.092 | -0.142 | 45.6 | 62 | 27.4 | -0.051 | +0.059 | 0.53 | -72 | 14 | -0.027 | 0.55 |
| K4 zayıf 5, trend şartsız | 5563 | 2115 | -0.157 | -0.207 | 52.1 | 64 | 22.5 | +0.051 | -0.108 | 0.58 | -69 | 25 | -0.004 | 0.51 |

Notlar:
- **Funding'in payı:**
  - Zayıf-5'te brüt getiri hafif artı (+0.075%), ama işlem başına ortalama -0.148% funding ödendi. Funding, komisyon kadar maliyet yarattı.
  - Sert düşmüş coinlerde funding oranı çoğunlukla negatif, yani short tarafı ödüyor. BTC short'ta funding artı.
- **Kazanma oranı:** %52 olmasına rağmen ortalama eksi. Short sıkışmalarında kayıplar, kazançlardan büyük.
- **K2 (en güçlü 5):** Sadece 618 işlem var, çünkü en güçlü coinler nadiren 4h düşüş trendindedir.
  - Ortalaması çok kötü (-1.76%), buna rağmen "zayıf-5 > K2" farkı anlamlı değil (p 0.67). Az ve dağınık günde gözlem var.
- **K4 (trend şartsız):** Zayıf-5 ile neredeyse aynı (fark -0.004%). Trend şartı bir şey katmadı.
- **Equity ve risk:** İşlem başına %1 risk olsa da günde 5'e kadar giriş yapılıyor ve pozisyonlar 72 saat tutuluyor. Bu yüzden aynı anda 15'e kadar açık pozisyon olabiliyor. MDD'ler bu yüzden %55–72.
- `veri_bitti`: Tutma süresi içinde delist olup son fiyattan kapanan işlemler. Zayıf-5'te 3, K4'te 6.

![equity](zayif/A_equity.png)

## Yıllara göre (zayıf-5, komisyon %0,15)

| Yıl | İşlem | Gün | Net % | Kazanma % | Stop % | Fark K1 (günlük %) | p tek | Hesap getirisi % (%1 risk) |
|---|---|---|---|---|---|---|---|---|
| 2021 | 701 | 301 | -1.470 | 47.5 | 24.7 | -0.533 | 0.96 | -36 |
| 2022 | 776 | 333 | +1.141 | 54.8 | 18.2 | +0.022 | 0.48 | +159 |
| 2023 | 729 | 311 | -0.899 | 48.3 | 22.9 | -0.092 | 0.69 | -40 |
| 2024 | 777 | 328 | -0.568 | 47.4 | 22.0 | -0.461 | 0.98 | -22 |
| 2025 | 822 | 340 | +0.347 | 56.7 | 20.0 | -0.135 | 0.63 | +28 |
| 2026 | 760 | 314 | -0.086 | 57.0 | 18.7 | +0.169 | 0.42 | -10 |

- Hiçbir yılda K1'e karşı anlamlı fark yok.
- 2022 (sürekli düşüş yılı) dışında sonuç ya eksi ya da sıfıra yakın.

## Düz Türkçe özet

Kriter geçmedi. 11 majör hariç, 2021–2026 arası, sonradan delist edilen coinler de dahil edildi. Bu veride, "son 7 günde BTC'ye göre en çok düşen ve 4h trendi aşağı olan 5 coini short'la, 72 saat tut" kuralı:
- aynı günlerde rastgele seçilen ve aynı trend şartını sağlayan coinleri **geçemedi**. Fark günlük −0,17%, p = 0,82;
- %0,15 komisyonla **eksi** kaldı (günlük −0,17%).

Kazanma oranı %52, ama zayıf coinlerde short'çu funding ödüyor ve sert yukarı sıçramalar kayıpları büyütüyor. Ön kayıttaki karar kuralına göre bu fikir kapanır. Test B, ön kayıtta yazdığı gibi sadece kayıt için çalışmaya devam eder. Karar Test A'ya göre verildi: edge yok.

## Test sayacı

- Bu, önceden kayıtlı tek bir ana test.
- Önceki görevlerin toplamı 401: Görev 1–7 = 369, E4 = 2, E5 = 30.
- Yeni toplam **402**, Bonferroni eşiği 0,05/402 ≈ 0,000124.
- Ana testin p'si 0,82, eşiğin çok uzağında.

## Test B

- `.github/workflows/zayif-b.yml` (main) her gün 10:23 UTC'de çalışır.
- Kodu sabitlenmiş commit'ten (`8a0f08e`) çalıştırır.
- Kayıtları `zayif-b-kayit` dalına yazar: `zayif/B_sinyal_kaydi.csv` (sadece ekleme) ve günlük yeniden hesaplanan sonuçlar.
- Değerlendirme en erken 2027-03-15'te yapılır.

## Sonraki test listesi (bu testte DENENMEDİ)

- Funding filtresi: Son funding oranı belirli bir eşiğin altında olan (short'un ödediği) coinleri atlamak. Bu fikir bu testin sonucundan doğdu, bu yüzden ancak yeni veride sınanabilir.
