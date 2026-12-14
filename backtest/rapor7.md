# Görev 7: Dip tuzağı short (1h) — rapor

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
| E1 Sa | 2081 → 2074 | -0.135 → -0.132 |
| E1 Sb | 2081 → 2074 | -0.034 → -0.031 |
| E2 Sa | 412 → 411 | -0.049 → -0.047 |
| E2 Sb | 412 → 411 | +0.006 → +0.009 |
| E3 Sa | 160 → 160 | -0.126 → -0.126 |
| E3 Sb | 160 → 160 | +0.104 → +0.104 |

## 1. On iki varyant

| Filtre | Varyant | n | Gün | Kazanma % | Başa baş % | z (gün) | Net R %0,10 | Net R %0,15 | Rastgele R | Fark | p fark | p net>0 | İleri test 1. / 2. yarı |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| filtreli | E1 Sa | 2074 | 916 | 33.8 | 33.3 | +0.36 | -0.132 | -0.206 | -0.093 | -0.039 | 0.81 | 1.00 | -0.147 / -0.117 |
| filtreli | E1 Sb | 2074 | 916 | 33.5 | 33.3 | +0.10 | -0.031 | -0.085 | -0.054 | +0.023 | 0.31 | 0.78 | -0.029 / -0.034 |
| filtreli | E2 Sa | 411 | 293 | 35.5 | 33.3 | +0.84 | -0.047 | -0.107 | -0.072 | +0.025 | 0.39 | 0.72 | -0.089 / -0.005 |
| filtreli | E2 Sb | 411 | 293 | 35.5 | 33.3 | +0.81 | +0.009 | -0.031 | +0.036 | -0.028 | 0.62 | 0.46 | -0.049 / +0.065 |
| filtreli | E3 Sa | 160 | 135 | 31.9 | 33.3 | -0.37 | -0.126 | -0.175 | -0.098 | -0.027 | 0.58 | 0.86 | -0.169 / -0.083 |
| filtreli | E3 Sb | 160 | 135 | 38.1 | 33.3 | +1.23 | +0.104 | +0.069 | +0.061 | +0.043 | 0.37 | 0.19 | +0.141 / +0.067 |
| filtresiz | E1 Sa | 4666 | 1750 | 34.3 | 33.3 | +1.12 | -0.114 | -0.189 | -0.102 | -0.012 | 0.65 | 1.00 | -0.126 / -0.102 |
| filtresiz | E1 Sb | 4666 | 1750 | 33.9 | 33.3 | +0.64 | -0.052 | -0.112 | -0.072 | +0.021 | 0.25 | 0.97 | -0.063 / -0.040 |
| filtresiz | E2 Sa | 1033 | 674 | 34.5 | 33.3 | +0.68 | -0.084 | -0.147 | -0.090 | +0.006 | 0.46 | 0.95 | -0.143 / -0.025 |
| filtresiz | E2 Sb | 1033 | 674 | 33.5 | 33.3 | +0.10 | -0.061 | -0.106 | -0.014 | -0.047 | 0.79 | 0.88 | -0.081 / -0.041 |
| filtresiz | E3 Sa | 307 | 247 | 35.5 | 33.3 | +0.74 | -0.013 | -0.062 | -0.038 | +0.025 | 0.40 | 0.56 | -0.039 / +0.012 |
| filtresiz | E3 Sb | 307 | 247 | 38.1 | 33.3 | +1.55 | +0.117 | +0.081 | +0.048 | +0.069 | 0.26 | 0.10 | +0.166 / +0.068 |

- Hiçbir varyant rastgele girişten anlamlı biçimde iyi değil. En küçük p fark 0,25.
- Hiçbiri Bonferroni eşiğine yaklaşmıyor. Görev 7 sonrası toplam 369 test, eşik 0,000136.
- En iyi görünen E3 Sb: filtreli n = 160, +0,104R, p net>0 = 0,19. Rastgele de +0,061R.

## 2. Stop teşhisi (filtreli, %0,10)

| Varyant | Stop mesafesi ortanca (ATR) | Boşuna stop % | Rastgelede boşuna stop % | Kazananların MAE %90 dilimi (R) | Kazanma % | Stop ×1,25 | ×1,5 | ×2 | Sb yerine Sa kullanılan % | 2. iğne dibine ulaşma % | Ulaşma süresi ortanca (mum) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 Sa | 0.79 | 46.8 | 46.5 | 0.84 | 33.8 | 38.4 | 43.6 | 50.8 | 0.0 | 80.2 | 10 |
| E1 Sb | 1.25 | 32.7 | 33.9 | 0.84 | 33.5 | 38.2 | 41.6 | 46.1 | 54.9 | 80.2 | 10 |
| E2 Sa | 0.87 | 40.1 | 43.1 | 0.85 | 35.5 | 40.4 | 44.3 | 52.8 | 0.0 | 72.5 | 16 |
| E2 Sb | 1.38 | 30.4 | 32.5 | 0.87 | 35.5 | 41.6 | 44.5 | 51.8 | 0.7 | 72.5 | 16 |
| E3 Sa | 1.27 | 35.0 | 37.3 | 0.73 | 31.9 | 36.2 | 39.4 | 45.6 | 0.0 | 76.9 | 9 |
| E3 Sb | 1.72 | 20.6 | 27.3 | 0.87 | 38.1 | 43.1 | 45.6 | 48.1 | 0.6 | 76.9 | 9 |

- **Boşuna stop:** Stop olan işlemin 5 gün içinde hedefe de ulaştığı durum. Oranı rastgele girişle aynı; stop özellikle kötü yerleştirilmemiş.
- **Kazananların MAE'si:** Kazanan işlemlerin %90'ı stopun 0,73–0,87'sine kadar geri çekiliyor.
- **Stopu genişletmek:** Aynı hedefle stop ×2 yapılınca kazanma oranı %46–53'e çıkıyor. Ama hedef artık 1R olduğu için başa baş %50 oluyor; kazanç yok.
- **2. iğnenin dibine geri dönüş:** İşlemlerin %72–80'inde fiyat 5 gün içinde 2. iğnenin dibine iniyor. Bu, stoptan önce ya da sonra olabilir; dolayısıyla tek başına kârlı bir işlem anlamına gelmiyor.
- **Sb yedekleme:** E1'de FVG çoğu zaman yok, bu yüzden işlemlerin %55'inde Sb yerine Sa kullanıldı.

## 3. Bölünmeler (sadece rapor, filtre değil; filtreli, %0,10, net R ve işlem sayısı)

Çeyrek sınırları her varyantın kendi işlemlerinden hesaplandı. E1 Sa için:
- 1. dip → 2. iğne mesafesi: 7, 10, 16 mum.
- 2. iğne derinliği: 0.25, 0.53, 0.92 ATR.

| Varyant | BTC 4h düşüşte | BTC 4h düşüşte değil | Mesafe Q1 | Q2 | Q3 | Q4 | Derinlik Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|---|---|---|---|---|---|
| E1 Sa | -0.12 (1599) | -0.17 (475) | -0.13 (519) | -0.04 (518) | -0.22 (518) | -0.14 (519) | -0.09 (519) | -0.03 (518) | -0.14 (518) | -0.27 (519) |
| E1 Sb | -0.04 (1599) | +0.01 (475) | -0.06 (519) | +0.01 (518) | -0.09 (518) | +0.00 (519) | -0.06 (519) | +0.06 (518) | -0.02 (518) | -0.10 (519) |
| E2 Sa | -0.03 (313) | -0.09 (98) | +0.18 (103) | -0.22 (103) | +0.01 (102) | -0.15 (103) | -0.16 (103) | +0.09 (103) | +0.02 (102) | -0.13 (103) |
| E2 Sb | -0.01 (313) | +0.08 (98) | -0.03 (103) | -0.16 (103) | -0.00 (102) | +0.22 (103) | -0.03 (103) | +0.01 (103) | +0.12 (102) | -0.06 (103) |
| E3 Sa | -0.14 (115) | -0.09 (45) | +0.06 (40) | -0.20 (40) | -0.09 (40) | -0.26 (40) | -0.05 (40) | -0.19 (40) | +0.02 (40) | -0.28 (40) |
| E3 Sb | +0.04 (115) | +0.27 (45) | +0.19 (40) | -0.06 (40) | +0.01 (40) | +0.28 (40) | +0.21 (40) | -0.13 (40) | +0.19 (40) | +0.15 (40) |

İyi görünen hücreler yeni strateji olarak sunulmuyor. Küçük örneklemde gürültü bekleniyor; bunlar ancak yeni veride test edilecek aday olabilir.

## 4. Görsel kontrol (`kontrol.html`, "Dip tuzağı" bölümü)

- 15 rastgele filtreli sinyal + 5 sınır örneği.
- Grafikler giriş mumunda kesildi; sonuç, coin ve tarih gizli. Kör etiketleme setiyle çakışma yok (aynı coin, ±48 saat).
- Sayısal kontrol: 15 örneğin hepsinde 9 madde uyuyor. Sınır örnekleri tam olarak reddedilme nedenlerinde uymuyor.
- Claude'un genel kararı (15 örnek): kısmen 9, evet 6.
- Senin kararların henüz gelmedi.

| sinyal_id | Grup | Giriş | Claude | Neden | Sayısal |
|---|---|---|---|---|---|
| 20f1741f9d | Dip örnek | E1 | evet | düşüş sonrası sıkışmada dip, daha aşağı iğne, BB ortaya tepki ve belirgin kırmızı ret mumu | hepsi uyuyor |
| 59d101bfce | Dip örnek | E1 | kısmen | 2. iğne dibin ancak 0.11×ATR altında; tepki tek mum, uzun yatay bölgenin içinde | hepsi uyuyor |
| cca37ca32f | Dip örnek | E2 | kısmen | giriş mumu güçlü yeşil, FVG alt kenarının yalnızca 0.02×ATR altında kapanıyor; gözle bir ret yok | hepsi uyuyor |
| c462355272 | Dip örnek | E1 | kısmen | tek mumluk sert iğne + sert yükseliş + sert ret; stop çok geniş (%5.5) | hepsi uyuyor |
| 0deebfffdc | Dip örnek | E1 | evet | net dip, 22 mum sonra daha derin iğne, BB ortaya tepki ve ret; 4h EMA yeni dönmüş | hepsi uyuyor |
| 00c2438e77 | Dip örnek | E1 | evet | düşüş trendinde dip, iğne, BB ortaya dokunup altında kapanış | hepsi uyuyor |
| b7111e141a | Dip örnek | E1 | kısmen | görünür bir tepki yok: fiyat yatay giderken BB orta bant fiyatın üstüne indi | hepsi uyuyor |
| db396ada4a | Dip örnek | E1 | kısmen | uzun iğne ve geri alım güzel; ret kapanışı orta bandın yalnızca 0.02×ATR altında | hepsi uyuyor |
| a5b64ecebc | Dip örnek | E1 | evet | sert düşüş sonrası dip, daha aşağı iğne, BB ortaya kadar tepki, altında kapanış | hepsi uyuyor |
| 939287c2e3 | Dip örnek | E1 | kısmen | 1h şekil uygun; 4h bağlamda EMA50 uzun süre yükselmiş, eğim yeni negatif | hepsi uyuyor |
| cfba2aed2c | Dip örnek | E1 | evet | iğne, güçlü yeşil tepki mumu orta banda, ardından kırmızı ret | hepsi uyuyor |
| 21fcc6aa5e | Dip örnek | E1 | evet | dip, iğne, orta banda tepki ve büyük kırmızı ret (−1.1×ATR) | hepsi uyuyor |
| d54783ec82 | Dip örnek | E1 | kısmen | tepki çok küçük: orta bant fiyatın üstüne indi, giriş mumu yeşil ve bandın hemen altında | hepsi uyuyor |
| e25436cfdb | Dip örnek | E1 | kısmen | 2. iğne dibin yalnızca 0.05×ATR altında; ret kapanışı 0.06×ATR | hepsi uyuyor |
| a9313c1193 | Dip örnek | E1 | kısmen | 1h fiyat uzun süredir EMA50 çevresinde yatay; düşüş trendi içindeki bir dip gibi görünmüyor | hepsi uyuyor |
| afb0455f24 | Dip sınır | E1 | kısmen | şekil kabul edilenlerle aynı; yalnızca giriş 1h EMA50'nin 0.03×ATR üstünde | uymuyor: 8 |
| fd9e314afd | Dip sınır | E1 | evet | gözle en temiz dip tuzağı örneklerinden; yalnızca iğne 26 mum sonra geldi | uymuyor: 2 |
| b5cde099ec | Dip sınır | E1 | hayır | giriş mumu orta bandın üstünde kapanıyor; ret yok, kural doğru eliyor | uymuyor: 5 |
| 31f15f2a66 | Dip sınır | E2 | hayır | fiyat FVG'nin içine yeşil mumla giriyor; ret yok, kural doğru eliyor | uymuyor: 5 |
| 80ecdb8bda | Dip sınır | E3 | hayır | orta bant/FVG bölgesinde kapanış; ret yok | uymuyor: 5 |

Görsel bulgular (kural değiştirilmedi; fikirler sonraki test listesinde):
- 1h'deki "1. dip"lerin bir kısmı, belirgin bir dip değil, küçük bir yatay salınımın dibi.
- Bazı ret kapanışları çok zayıf: seviyenin en fazla 0,06×ATR altında.
- Bazı "tepkiler", fiyatın yükselmesi değil, BB orta bandının fiyatın üstüne inmesi.
- "Dolmamış FVG" tanımı (sonraki hiçbir high üst kenara değmedi) büyük ölçüde doldurulmuş boşlukları da kabul ediyor.
- Gözle en temiz örnek, sınır örneği fd9e314afd: 2. iğne 26 mum sonra geldi, kural 24 mum diyor.

## 5. Sonradan eklenen keşif testleri (sonuçlar görüldükten SONRA; test sayısına eklendi, karar vermez)

### E4: 2. dipten sonra FVG'ye ilk dokunuşta limit short (kullanıcı fikri)

- Kurulum aynı. Giriş: FVG alt kenarına ilk dokunuşta, 2. iğneden sonraki 30 mum içinde. Stop FVG üstü + 0,25×ATR, hedef 2R.
- Sayım: 15045 kurulum, 4743 FVG'li, 1504 FVG'ye ulaşan, 718 filtreli.
- Sonuçlar: tümü stop 991, hedef 465, süre doldu 19; filtreli stop 472, hedef 229, süre doldu 9.

| Filtre | Komisyon % | n | Kazanma % | Başa baş % | Net R | Rastgele R | p fark | İleri test 1. / 2. yarı |
|---|---|---|---|---|---|---|---|---|
| filtreli | 0.10 | 710 | 32.3 | 33.3 | -0.135 | -0.064 | 0.85 | -0.100 / -0.169 |
| filtreli | 0.15 | 710 | 32.3 | 33.3 | -0.198 | -0.126 | 0.85 | -0.155 / -0.241 |
| filtresiz | 0.10 | 1475 | 31.5 | 33.3 | -0.170 | -0.113 | 0.89 | -0.155 / -0.186 |
| filtresiz | 0.15 | 1475 | 31.5 | 33.3 | -0.241 | -0.180 | 0.90 | -0.215 / -0.268 |

Sonuç: Filtreli işlemlerin yaklaşık 3'te 1'i 2R'ye ulaşıyor. Bu başa başın altında ve rastgeleden kötü. Edge yok.

### E5: Yapısal stop ve 3R/4R (kullanıcının işlem yönetimi fikri)

- Yapısal stop: 1. dipten önceki son swing high.
- Hedefler: 2. iğne dibi, 3R ya da 4R.
- Ayrıca orijinal Sa stopuyla 3R ve 4R.

Filtreli, %0,10:

| Varyant | n | R (ortanca) | Stop % (ortanca) | Kazanma % | Başa baş % | Net R | Rastgele R | p fark | İleri test 1. / 2. yarı | En uzun kayıp serisi |
|---|---|---|---|---|---|---|---|---|---|---|
| E1 Sa 3R | 2074 | 3.00 | 0.86 | 25.5 | 25.0 | -0.124 | -0.075 | 0.810 | -0.170 / -0.078 | 27 |
| E1 Sa 4R | 2074 | 4.00 | 0.86 | 20.3 | 20.0 | -0.116 | -0.107 | 0.557 | -0.142 / -0.090 | 33 |
| E1 yapi 3R | 2068 | 3.00 | 3.21 | 19.7 | 25.0 | +0.079 | -0.020 | 0.043 | +0.123 / +0.036 | 37 |
| E1 yapi 4R | 2068 | 4.00 | 3.21 | 13.4 | 20.0 | +0.066 | +0.033 | 0.307 | +0.112 / +0.020 | 37 |
| E1 yapi W | 2068 | 0.50 | 3.21 | 64.0 | 64.8 | +0.039 | +0.001 | 0.331 | +0.112 / -0.035 | 12 |
| E2 Sa 3R | 411 | 3.00 | 1.04 | 25.5 | 25.0 | -0.066 | -0.046 | 0.569 | -0.131 / -0.001 | 16 |
| E2 Sa 4R | 411 | 4.00 | 1.04 | 20.4 | 20.0 | -0.058 | -0.050 | 0.528 | -0.200 / +0.082 | 19 |
| E2 yapi 3R | 411 | 3.00 | 4.37 | 15.1 | 25.0 | +0.060 | -0.001 | 0.258 | +0.051 / +0.068 | 11 |
| E2 yapi 4R | 411 | 4.00 | 4.37 | 10.2 | 20.0 | +0.103 | +0.031 | 0.242 | +0.089 / +0.117 | 11 |
| E2 yapi W | 411 | 0.59 | 4.37 | 63.3 | 62.9 | -0.014 | -0.033 | 0.357 | -0.054 / +0.027 | 6 |
| E3 Sa 3R | 160 | 3.00 | 1.31 | 24.4 | 25.0 | -0.067 | +0.042 | 0.749 | -0.040 / -0.094 | 11 |
| E3 Sa 4R | 160 | 4.00 | 1.31 | 18.8 | 20.0 | -0.060 | +0.010 | 0.643 | -0.078 / -0.042 | 16 |
| E3 yapi 3R | 160 | 3.00 | 3.99 | 14.4 | 25.0 | +0.018 | -0.060 | 0.291 | +0.105 / -0.069 | 9 |
| E3 yapi 4R | 160 | 4.00 | 3.99 | 10.0 | 20.0 | +0.084 | -0.038 | 0.226 | +0.182 / -0.014 | 9 |
| E3 yapi W | 160 | 0.42 | 3.99 | 66.2 | 70.6 | -0.097 | -0.008 | 0.916 | -0.150 / -0.044 | 4 |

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
- Filtreli 2R sinyallerinin ilk yarısından hesaplandı. İkinci yarı 2023-09-19'den başlıyor.
- Hız: 0.341, 0.463, 0.682.
- En büyük mum: 1.20, 1.56, 2.00.
- Q1 en yavaş / en küçük mum.

Filtreli, %0,10 (%0,15 ayrı sütunda):

| Ölçüt | Çıkış | Grup | n | Kazanma % | Başa baş % | Net R %0,10 | Net R %0,15 | Rastgele R | p fark | p net>0 | 1. yarı (n) / 2. yarı (n) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| hiz | 2R | Q1 | 184 | 30.4 | 33.3 | -0.144 | -0.211 | -0.121 | 0.57 | 0.91 | +0.084 (89) / -0.357 (95) |
| hiz | 2R | Q2 | 193 | 29.5 | 33.3 | -0.240 | -0.308 | -0.176 | 0.70 | 0.99 | -0.167 (88) / -0.301 (105) |
| hiz | 2R | Q3 | 170 | 34.7 | 33.3 | -0.073 | -0.133 | -0.123 | 0.35 | 0.74 | -0.095 (89) / -0.049 (81) |
| hiz | 2R | Q4 | 163 | 35.0 | 33.3 | -0.064 | -0.121 | -0.127 | 0.34 | 0.69 | -0.224 (89) / +0.128 (74) |
| hiz | 2R | Q1+Q2 | 377 | 30.0 | 33.3 | -0.193 | -0.261 | -0.149 | 0.69 | 0.99 | -0.041 (177) / -0.328 (200) |
| hiz | 2R | Q3+Q4 | 333 | 34.8 | 33.3 | -0.069 | -0.127 | -0.125 | 0.29 | 0.78 | -0.160 (178) / +0.035 (155) |
| hiz | 2R | hepsi | 710 | 32.3 | 33.3 | -0.135 | -0.198 | -0.138 | 0.48 | 0.99 | -0.100 (355) / -0.169 (355) |
| hiz | 3R | Q1 | 184 | 17.9 | 25.0 | +0.207 | +0.191 | +0.032 | 0.09 | 0.04 | +0.161 (89) / +0.250 (95) |
| hiz | 3R | Q2 | 193 | 11.9 | 25.0 | -0.209 | -0.226 | +0.064 | 0.99 | 0.98 | -0.095 (88) / -0.305 (105) |
| hiz | 3R | Q3 | 170 | 15.9 | 25.0 | +0.060 | +0.043 | +0.042 | 0.45 | 0.32 | +0.170 (89) / -0.062 (81) |
| hiz | 3R | Q4 | 163 | 15.3 | 25.0 | -0.020 | -0.038 | +0.027 | 0.62 | 0.56 | -0.257 (89) / +0.264 (74) |
| hiz | 3R | Q1+Q2 | 377 | 14.9 | 25.0 | -0.006 | -0.022 | +0.048 | 0.72 | 0.53 | +0.034 (177) / -0.041 (200) |
| hiz | 3R | Q3+Q4 | 333 | 15.6 | 25.0 | +0.020 | +0.003 | +0.035 | 0.55 | 0.42 | -0.043 (178) / +0.094 (155) |
| hiz | 3R | hepsi | 710 | 15.2 | 25.0 | +0.006 | -0.010 | +0.042 | 0.68 | 0.46 | -0.005 (355) / +0.018 (355) |
| en_buyuk | 2R | Q1 | 200 | 28.0 | 33.3 | -0.330 | -0.417 | -0.201 | 0.86 | 1.00 | -0.360 (89) / -0.307 (111) |
| en_buyuk | 2R | Q2 | 187 | 32.6 | 33.3 | -0.152 | -0.219 | -0.082 | 0.71 | 0.92 | -0.055 (88) / -0.238 (99) |
| en_buyuk | 2R | Q3 | 156 | 34.6 | 33.3 | -0.070 | -0.126 | -0.285 | 0.06 | 0.72 | -0.062 (89) / -0.081 (67) |
| en_buyuk | 2R | Q4 | 167 | 34.7 | 33.3 | +0.059 | +0.021 | +0.013 | 0.38 | 0.33 | +0.076 (89) / +0.039 (78) |
| en_buyuk | 2R | Q1+Q2 | 387 | 30.2 | 33.3 | -0.244 | -0.321 | -0.144 | 0.87 | 1.00 | -0.208 (177) / -0.275 (210) |
| en_buyuk | 2R | Q3+Q4 | 323 | 34.7 | 33.3 | -0.004 | -0.050 | -0.131 | 0.11 | 0.52 | +0.007 (178) / -0.017 (145) |
| en_buyuk | 2R | hepsi | 710 | 32.3 | 33.3 | -0.135 | -0.198 | -0.138 | 0.48 | 0.99 | -0.100 (355) / -0.169 (355) |
| en_buyuk | 3R | Q1 | 200 | 17.5 | 25.0 | -0.069 | -0.092 | +0.141 | 0.92 | 0.70 | -0.187 (89) / +0.026 (111) |
| en_buyuk | 3R | Q2 | 187 | 15.5 | 25.0 | -0.055 | -0.072 | -0.012 | 0.63 | 0.69 | +0.078 (88) / -0.174 (99) |
| en_buyuk | 3R | Q3 | 156 | 18.6 | 25.0 | +0.180 | +0.166 | +0.037 | 0.17 | 0.09 | +0.022 (89) / +0.390 (67) |
| en_buyuk | 3R | Q4 | 167 | 9.0 | 25.0 | +0.003 | -0.009 | -0.011 | 0.46 | 0.49 | +0.068 (89) / -0.071 (78) |
| en_buyuk | 3R | Q1+Q2 | 387 | 16.5 | 25.0 | -0.062 | -0.082 | +0.067 | 0.89 | 0.75 | -0.055 (177) / -0.068 (210) |
| en_buyuk | 3R | Q3+Q4 | 323 | 13.6 | 25.0 | +0.089 | +0.076 | +0.012 | 0.22 | 0.17 | +0.045 (178) / +0.142 (145) |
| en_buyuk | 3R | hepsi | 710 | 15.2 | 25.0 | +0.006 | -0.010 | +0.042 | 0.68 | 0.46 | -0.005 (355) / +0.018 (355) |

Ana soru — yavaş grup, sert gruptan iyi mi? (tek yönlü, gün kümelemeli):

| Ölçüt | Çıkış | Komisyon % | Karşılaştırma | Fark R | z | p (yavaş daha iyi) |
|---|---|---|---|---|---|---|
| hiz | 2R | 0.10 | Q1 − Q3+Q4 | -0.075 | -0.54 | 0.70 |
| hiz | 2R | 0.10 | Q1+Q2 − Q3+Q4 | -0.124 | -1.05 | 0.85 |
| hiz | 2R | 0.15 | Q1 − Q3+Q4 | -0.084 | -0.59 | 0.72 |
| hiz | 2R | 0.15 | Q1+Q2 − Q3+Q4 | -0.133 | -1.12 | 0.87 |
| hiz | 3R | 0.10 | Q1 − Q3+Q4 | +0.186 | +1.23 | 0.11 |
| hiz | 3R | 0.10 | Q1+Q2 − Q3+Q4 | -0.027 | -0.21 | 0.58 |
| hiz | 3R | 0.15 | Q1 − Q3+Q4 | +0.188 | +1.24 | 0.11 |
| hiz | 3R | 0.15 | Q1+Q2 − Q3+Q4 | -0.026 | -0.20 | 0.58 |
| en_buyuk | 2R | 0.10 | Q1 − Q3+Q4 | -0.327 | -2.33 | 0.99 |
| en_buyuk | 2R | 0.10 | Q1+Q2 − Q3+Q4 | -0.241 | -2.00 | 0.98 |
| en_buyuk | 2R | 0.15 | Q1 − Q3+Q4 | -0.367 | -2.60 | 1.00 |
| en_buyuk | 2R | 0.15 | Q1+Q2 − Q3+Q4 | -0.271 | -2.24 | 0.99 |
| en_buyuk | 3R | 0.10 | Q1 − Q3+Q4 | -0.158 | -0.99 | 0.84 |
| en_buyuk | 3R | 0.10 | Q1+Q2 − Q3+Q4 | -0.151 | -1.17 | 0.88 |
| en_buyuk | 3R | 0.15 | Q1 − Q3+Q4 | -0.168 | -1.05 | 0.85 |
| en_buyuk | 3R | 0.15 | Q1+Q2 − Q3+Q4 | -0.158 | -1.23 | 0.89 |

- **2R çıkışta yavaş yarı sert yarıdan iyi değil, aksine kötü:** Q1+Q2 −0,19R, Q3+Q4 −0,07R.
- **"En büyük tek mum" ölçütünde ters yön daha belirgin:** Küçük mumlu (yavaş) düşüşler, büyük mumlu (sert) düşüşlerden kötü. Q1 − (Q3+Q4) = −0,33R, z −2,3. Bu, hipotezin tersi yönde ve sonradan bakılmış bir bulgu.
- **3R'da Q1 nominal olarak iyi görünüyor:** +0,207R, p net>0 = 0,04, rastgeleye karşı p 0,09. Ama Q2 −0,209R. 6 test ve toplam 437 test içinde bu tutarlı değil; Bonferroni eşiği 0,000114.
- **Görsel kontrol** (`kontrol.html` "Yavaş dip" bölümü, 15 grafik; senin kararın bekleniyor). Claude'un kararı:

| Grup | evet | kısmen | hayır |
|---|---|---|---|
| Sert dip  | 0 | 2 | 3 |
| Yavaş dip | 3 | 6 | 1 |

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
