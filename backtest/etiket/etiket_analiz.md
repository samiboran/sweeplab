## Etiket analizi

Etiket dosyası: `etiketler.json`; 300 etiket, 300 tanesi cevap anahtarıyla eşleşti. Hedef 300. Sonuç ölçüsü: S1 stop, 3R hedef, net R (%0.10).

> Not: "girerdim" kararları **kör** verildi (grafik dolum mumundan önce kesik, coin/tarih/sonuç gizli). Yine de bu analizdeki her p-değeri ek bir testtir; rapor2'deki toplam test sayısına eklenmeli.

### 1. Örtüşme: kodun sinyallerinin kaçına "girerdim"

| grup | n | girerdim % |
|---|---|---|
| tümü | 300 | 46.7 |
| trend filtreli | 77 | 45.5 |
| filtresiz (geçmeyen) | 223 | 47.1 |

Trend filtresi ile "girerdim" ilişkisi: Fisher exact p = 0.8947

### 2. Girerdim vs Girmezdim (sonuç farkı)

| grup | n | kazanma % (S1) | net R S1 | net R S0 / S2 |
|---|---|---|---|---|
| girerdim | 140 | 20.7 | -0.028 | 0.026 / -0.056 |
| girmezdim | 160 | 20.0 | -0.011 | -0.201 / -0.088 |

Fark (girerdim − girmezdim): net R -0.017 (permütasyon p = 0.9316), kazanma +0.7 puan (p = 0.8897); 10,000 karıştırma.
- trend filtreli: n=77, girerdim 35, fark net R -0.116 (p = 0.7617)
- filtresiz: n=223, girerdim 105, fark net R +0.021 (p = 0.9308)

**İstatistiksel güç** (α=0.05 iki yönlü, güç %80, mevcut n=140/160): yakalanabilecek en küçük fark ≈ **0.53 R** net R'de (işlem başı sd 1.63R) ve **13.0 puan** kazanma oranında. Bundan küçük gerçek farklar bu örneklemle görünmez.

### 3. "Girmezdim" nedenleri

Her neden için o nedenin işaretlendiği işlemlerin sonucu (bir işlem birden çok nedene girebilir). Karşılaştırma: aynı nedenin işaretlenmediği TÜM işlemler.

| neden | n | kazanma % | net R | diğerleri net R | fark | p (perm.) |
|---|---|---|---|---|---|---|
| düşüş zayıf | 0 | | | | | |
| iğneler dağınık | 12 | 16.7 | -0.245 | -0.009 | -0.236 | 0.6348 |
| trend ters/yatay | 17 | 17.6 | -0.071 | -0.016 | -0.055 | 0.8954 |
| sıkışık/konsolidasyon | 7 | 57.1 | 1.674 | -0.059 | +1.733 | 0.0056 |
| tepki fazla derin | 0 | | | | | |
| tepki yetersiz | 10 | 20.0 | -0.221 | -0.012 | -0.209 | 0.6938 |
| stop çok yakın | 0 | | | | | |
| diğer | 0 | | | | | |

### 4. Gözüm kuralla aynı şeyi mi görüyor? ("trend ters/yatay" ↔ trend filtresi)

```
filtre: trend short    False  True 
göz: trend ters/yatay              
False                    209     74
True                      14      3
```
Uyum (göz "ters/yatay" ⇔ filtre geçmedi): %29.3, Cohen κ = 0.01, Fisher p = 0.5739

### 5. Holdout: nedenlerden kural türetme

Etiketler seed `2027` ile rastgele ikiye bölündü (A=150, B=150). Kural **yalnızca A'da** türetildi: A'da en az 5 kez işaretlenen ve ortalama net R'si A ortalamasının (0.117) altında kalan nedenler → bu nedenlerden biri varsa işlemi atla. Türetilen nedenler: **trend ters/yatay, tepki yetersiz**.

| yarı | kural | n tutulan | net R tutulan | n atılan | net R atılan | fark | p (perm.) |
|---|---|---|---|---|---|---|---|
| A (türetme) | türetilen nedenler | 134 | 0.174 | 16 | -0.364 | +0.538 | 0.2402 |
| A (türetme) | sadece girerdim | 63 | 0.330 | 87 | -0.037 | +0.367 | 0.1858 |
| B (test) | türetilen nedenler | 140 | -0.190 | 10 | 0.347 | -0.537 | 0.2505 |
| B (test) | sadece girerdim | 77 | -0.320 | 73 | 0.020 | -0.341 | 0.1872 |

Geçerli sayılacak olan **B (test)** satırlarıdır; A satırları türetildiği veride ölçüldüğü için iyimserdir.

