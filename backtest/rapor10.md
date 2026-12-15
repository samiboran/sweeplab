# Görev 10: Efe tarzını kurala dökme, test etme ve canlı takip

## Özet

- **K1 kriteri kâğıt üzerinde geçti, ama işlenebilir bir edge yok.**
  - **Kriterin dediği:** Gün bazında K1 +%0,110, kontrol −%0,096. Fark +%0,205, p ≈ 7·10⁻¹⁹.
  - **Gerçekte olan:** İşlem başına K1 net **−%0,105**, rastgele kontrol −%0,093. K1 rastgeleden iyi değil, biraz kötü.
  - **Neden ayrışıyor:** Günlük ortalama, tek sinyalli bir günle 80 sinyalli bir günü eşit ağırlıkla sayıyor. Bunu gerçek bir portföyde uygulamak, gün içinde gelecek sinyal sayısını önceden bilmeyi gerektirir (aşağıda §3).
- **K2 aynı tabloyu gösteriyor.** İşlem başına −%0,238, kontrol −%0,237, yani fark yok.
- **Yön bilgisi.** Aynı anlarda ters yön her iki kuralda da daha kötü: K1 sinyalinde long −%0,276, K2 sinyalinde short −%0,188. Ama iki yönün çıkış yapıları simetrik değil (stop mesafeleri farklı). Bu, yön bilgisi için kanıt sayılmaz.
- **%1 risk ile equity.** İki kuralda da hesap sıfırın altına iniyor (max DD −%108 ile −%115). Günde onlarca eşzamanlı işlemde işlem başına %1 risk zaten sürdürülebilir değil.
- **Sonuç: edge yok.** Kural rastgele saatlere göre para kazandırmıyor; komisyon öncesi brüt bile ancak +%0,045 (K1).

**Test sayacı:** 451 → **457** (ön kayıtlı 4 test + düzeltilmiş kontrolle 2 test; bkz. §2). Bonferroni eşiği 0,05/457 ≈ 0,000109.

## 1. Ön kayıt ve sıra

| adım | commit | içerik |
|---|---|---|
| ön kayıt | **`13256eb`** | `onkayit_efe.md`, bölüm 1 metni değiştirilmeden (sha256 `7c85bc8c0abcbd9fee9aeeb86dc5c432c20ac5f85257cd7cac9faf4efc462f01`) |
| yorumlar + test kodu | `edf3212` | `efe-yorumlar.md` §1–16, `efe.py`. Sonuç hesaplanmadan önce; yalnızca sentetik veri ve sinyal sayısıyla mekanik kontrol yapıldı |
| ilk çalıştırma | — | sonuçlar `efe/ozet_v1_ayni_gun_HATALI.*` |
| kontrol düzeltmesi | `e9a8519` | `efe-yorumlar.md` §17. Düzeltilmiş kontrolle ikinci çalıştırma bu commit'ten sonra |
| canlı takip kodu | `81f4958` | `efe_b.py`, workflow'da sabit |
| workflow | `74cc6b3` (main) | `.github/workflows/efe-b.yml` |

**Not:** Görev metni canlı takip kodunun "`onkayit_efe.md` commit'inde sabit" olmasını istiyordu. Ön kayıt commit'i kod içermiyordu, çünkü ön kayıt koddan önce yapılmalıydı. Bu yüzden kod ayrı bir commit'e (`81f4958`) sabitlendi. Bu commit, canlı dönem (2026-12-15) başlamadan önce yapıldı.

## 2. Kontroldeki hata ve düzeltme (sonuç görüldükten sonra, açıkça)

- **Hata:** İlk çalıştırmada rastgele kontrol saatleri K1 işleminin **aynı günü** içinden çekildi (benim yorumum, §10). Bu ileriye bakıyor. K1 günü tanım gereği +%3 yükselişin olduğu gün; yükselişten önceki saatlerde açılan rastgele short'lar o yükselişe yakalanıyor. Kontrol yapay olarak −%1,0/işleme düştü (K2'de de −%1,0).
- **Düzeltme:** Ön kayıt metni "aynı gün" demiyor. Kontrol, ön kayıt metnine uygun ve ileriye bakmayan şekle getirildi: aynı coin, coinin evrende olduğu **tüm dönem**, K1 trend koşulu sağlanan saatler. Kural, eşik ve çıkışlar değişmedi.
- Düzeltme kararı sonuç görüldükten sonra alındı. İlk sonuç geçersiz ama kayıtta duruyor.
- Düzeltilmiş kontrol de kriteri geçirdi. Yani düzeltme kararı sonucu "kurtarmak" için alınmadı, sonucu değiştirmedi.

## 3. Ana sonuçlar (2021-01 – 2026-11, günde ilk 60 coin, LIT hariç; 539 coin, 2159 gün)

| | K1 short | K2 long |
|---|---|---|
| işlem / gün | 65.045 / 1.951 | 83.799 / 1.864 |
| brüt / işlem | +%0,045 | −%0,090 |
| funding / işlem | −%0,000 | +%0,001 |
| net / işlem, %0,10 | −%0,055 | −%0,188 |
| net / işlem, %0,15 | **−%0,105** | **−%0,238** |
| kazanma / hedef / stop / süre | %51,0 / %50,6 / %47,9 / %1,6 | %49,6 / %49,4 / %49,8 / %0,9 |
| **günlük ort. (kriter), %0,15** | **+%0,110** | +%0,133 |
| kontrol günlük ort. | −%0,096 | −%0,237 |
| fark (t, p tek yönlü) | +%0,205 (t 8,9; p 7·10⁻¹⁹; NW p 1·10⁻¹⁸) | +%0,369 (t 15,8; p 3·10⁻⁵³) |
| **işlem ağırlıklı: kural / kontrol** | **−%0,105 / −%0,093** | **−%0,238 / −%0,243** |
| ters yön net / işlem (%0,15) | long −%0,276 | short −%0,188 |
| kural − ters, günlük (p) | +%0,83 (p 3·10⁻³³) | +%1,15 (p 4·10⁻³⁵) |
| %1 risk equity sonu / max DD / en uzun kayıp serisi | ≈0 / −%115 / 181 | ≈0 / −%109 / 139 |
| açılamayan sinyal (giriş stopun ötesinde) | 0 | 0 |

**Günlük ortalama neden yanıltıcı** (K1, %0,15, gün başına işlem sayısına göre):

| günde K1 işlemi | gün | işlem | K1 günlük | kontrol | fark |
|---|---|---|---|---|---|
| 1 | 119 | 119 | +%0,60 | −%0,13 | +%0,73 |
| 2–3 | 174 | 428 | +%0,24 | −%0,11 | +%0,35 |
| 4–10 | 436 | 2.969 | +%0,21 | −%0,09 | +%0,31 |
| 11–30 | 575 | 10.785 | +%0,09 | −%0,10 | +%0,18 |
| >30 | 647 | 50.744 | **−%0,07** | −%0,09 | +%0,02 |

İşlemlerin %78'i, 30'dan fazla coinin aynı gün tepki verdiği günlerde. Bunlar piyasa genelindeki toparlanmalar ve orada K1 kaybediyor. Kural yalnızca az sayıda coinin tek başına yükseldiği günlerde iyi görünüyor. Ama bir günün "az sinyalli" olacağı gün bitmeden bilinemez. Günlük ortalama bu bilgiyi farkında olmadan kullanıyor. K2'de de aynı yapı var (1 işlemli günler +%0,93, >30 işlemli günler −%0,15).

Bu, ön kayıtlı kriterin kendisinin zayıf yanı. Sonuca bakıp kriteri değiştirmiyorum. Kriter formal olarak geçti, ancak bu bir edge değil. "Az coinin tek başına tepki verdiği anlarda K1" fikri sonraki test listesinde (§6).

## 4. Kırılımlar (karar vermez, %0,15)

**K1:**

| kırılım | değer | işlem | net / işlem | brüt / işlem | günlük ort. |
|---|---|---|---|---|---|
| yıl | 2021 | 13.409 | −%0,157 | −%0,010 | +%0,094 |
| | 2022 | 12.259 | −%0,128 | +%0,024 | +%0,157 |
| | 2023 | 5.472 | −%0,128 | +%0,020 | +%0,087 |
| | 2024 | 10.495 | −%0,066 | +%0,083 | +%0,192 |
| | 2025 | 13.126 | −%0,041 | +%0,111 | +%0,206 |
| | 2026 | 10.284 | −%0,123 | +%0,031 | −%0,085 |
| BTC 4h trendi | aşağı | 40.394 | −%0,089 | +%0,062 | +%0,075 |
| | yukarı | 24.651 | −%0,132 | +%0,017 | +%0,118 |
| coin 30g getirisi | Q1 (en zayıf, < −%31,9) | 16.262 | −%0,140 | +%0,011 | +%0,116 |
| | Q2 | 16.261 | −%0,082 | +%0,068 | +%0,165 |
| | Q3 | 16.261 | −%0,099 | +%0,051 | +%0,130 |
| | Q4 (en güçlü, > +%13,4) | 16.261 | −%0,101 | +%0,050 | +%0,066 |
| funding aralığı | 8h | 44.003 | −%0,102 | +%0,046 | +%0,173 |
| | 4h | 19.481 | −%0,113 | +%0,039 | +%0,045 |
| | 1h | 1.066 | −%0,114 | +%0,058 | +%0,013 |
| hedef varyantı | −%1 | 65.045 | −%0,186 | −%0,036 | −%0,051 |
| | −%2 (kural) | 65.045 | −%0,105 | +%0,045 | +%0,110 |
| | −%3 | 65.045 | −%0,067 | +%0,084 | +%0,232 |

- Hiçbir yılda işlem başına net artı değil.
- Zayıf coin (Q1) daha iyi değil, tersine en kötü.
- Hedef uzadıkça brüt artıyor (−%3: +%0,084), ama yine komisyonu karşılamıyor.

**K2** (kısaca):
- 2023 hariç her yıl işlem başına net eksi; 2023: +%0,101.
- 1h funding'li coinlerde −%0,65.
- Hedef −%1: −%0,35; hedef +%3: −%0,22.

Tam tablolar: `efe/kirilimlar_K1.csv`, `efe/kirilimlar_K2.csv`.

## 5. Canlı takip

- **Görev:** `.github/workflows/efe-b.yml` (main), her gün 11:47 UTC. Kod `81f4958` commit'inde sabit (`backtest/efe_b.py` + `efe.py`).
- **Kayıtlar `efe-kayit` dalına yalnızca satır ekleyerek yazılıyor:**
  - `efe_sinyal_kaydi.csv`: 2026-12-15'ten itibaren her K1/K2 sinyali.
  - `efe_sonuc_kaydi.csv`: 24 saati dolan işlemlerin sonucu. Funding o an yayınlanmış veriyle; `funding_kesin` sütunu.
  - `efe_evren_kaydi.csv`: günlük evren.
  - `efe_kayit.csv` + `efe_api/<tarih>.json`: Efe'nin işlemleri.
- **Efe'nin işlemleri:**
  - Okunan adres: `https://www.winningcircle.io/api/efe-yolda/okx`.
  - Bu ortamdan erişim yok (proxy 403). Okuma, GitHub Actions'tan günde en fazla bir istekle yapılıyor (aynı UTC günü için dosya varsa istek atılmıyor). Form, giriş ya da başka bir sayfa yok.
  - İlk deneme çalıştırmasının sonucu aşağıda.
- **Yerel deneme:** 7 coin, 20 Kasım'dan itibaren. Mekanik doğrulandı: ikinci çalıştırmada 0 yeni satır, LIT hariç.
- **Değerlendirme en erken 2027-03-15:**
  1. K1/K2 taze veride, aynı kriterle. Bu raporun §3'teki uyarısı nedeniyle işlem ağırlıklı sonuç da yan yana verilecek.
  2. Efe'nin girişlerinin kaçı aynı saatte bir K1/K2 sinyaliyle örtüşüyor.
  3. Efe'nin taze dönem getirisi ve max DD'si.

**İlk çalıştırma (elle tetiklendi, 2026-12-14 14:18 UTC, başarılı; `efe-kayit` commit `04476f2`):**
- Veri: 908 sembol, 2026-12-14 00:00'a kadar. Canlı dönem henüz başlamadığı için sinyal satırı yok.
- Efe adresi: GitHub Actions'tan **erişilebilir** (HTTP 200). Yanıtta 50 kapanmış işlem, 1 açık pozisyon ve hesap özetleri var (toplam 48.931 $, başlangıç 40.000 $, +%22,3; manuel 38.568 $, bot 10.363 $). Bunlar `efe_kayit.csv`'ye 106 satır olarak yazıldı.
- Bu okuma, adım 0'ın (gerçek saatler) kaynağı oldu: rapor9 "gerçek saatlerle" bölümü.

## 6. Sonraki test listesi (çalıştırılmadı)

1. **"Yalnız tepki" K1:** Sinyal anında son N saatte (ör. 6) K1 koşulunu sağlayan coin sayısı küçükse (ör. ≤ 3) short. Gün sonunu beklemeyen, nedensel bir versiyon. §3'teki günlük/işlem ayrışmasının gerçek olup olmadığını ölçer. Yeni veride, ön kayıtla.
2. **Simetrik bariyerle yön testi:** K1 ve K2 anlarında ±1 ATR veya ±%2 bariyer, hangisi önce (Görev 8 Bölüm 2'deki gibi). Çıkış yapısı asimetrisi olmadan yön bilgisini ölçer.
3. **Piyasa geneli filtre:** BTC'nin ya da evrenin ortanca coininin son 24 saatlik getirisi +%3'ün altındayken K1.
4. **Maker emirle K1 −%3 varyantı:** Brüt +%0,084; gidiş-dönüş maliyet %0,04 civarına inerse yeniden ölçülmeli.
5. **Risk boyutlandırma:** Aynı anda açık işlem sayısına göre bölünmüş risk (ör. günlük toplam %2). İşlem başına %1 riskin çöküşünü önleyen bir kural, ancak yeni veride.
6. **Efe'nin gerçek yöntemi (rapor9 "gerçek saatlerle"): ortalama maliyetle ekleme.** K1/K2 tipi girişte ilk pozisyon, aleyhe %1–3 harekette ekleme, ortalamaya göre küçük hedef, stop yok ya da çok uzak. Bu profil büyük ama seyrek zararlar üretir (BTC long: marjın −%201'i). Kuyruk riski ölçülerek, yeni veride.
7. **K1/K2 hedefi 2R (stop mesafesinin 2 katı).** Keşif betiği `kesif_2r.py` (test değil, p yok, sayaca eklenmedi) aynı veride ücretten önce artıda, %0,15 ücretten sonra eksi çıktı (K1 −13.443 $, K2 −19.043 $ / 300 $ pozisyon). Aynı veride bakıldığı için kanıt değil. Ancak ön kayıtla, yeni veride (canlı dönem) ve düşük ücret senaryosuyla ayrı test edilebilir.
