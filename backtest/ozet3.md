## Özet (düz Türkçe)

**Sonuç: yapısal benzerlik bulunamadı.** Kazançların zamanda, rejimde ya da grafik şeklinde, ikinci yarıda da tutan ve çoklu test düzeltmesinden sağ çıkan bir düzeni yok.

1. **Kazançlar zamanda rastgeleden fazla kümeleniyor mu? Hayır.**
   - Tüm coinler birlikte sıralanınca kazanç/kayıp dizisi güçlü biçimde kümeleniyor (runs z = −11.1, acf1 = 0.34).
   - Ama aynı anlarda diğer coinlerde açılan kontrol short'ları da birebir aynı kümelenmeyi gösteriyor (z = −11.0, acf1 = 0.35). Bu, aynı saatlerde bütün piyasanın birlikte hareket etmesinden kaynaklanıyor; stratejiye özgü değil.
   - Coin bazında kümelenme yok. Tek istisna BNB'de Ljung–Box p = 0.016; çoklu test düzeltmesinden sonra düşüyor.

2. **Kümeler hangi rejime denk geliyor? İki yarıda farklı rejimlere, yani sabit bir rejim yok.**
   - İkinci yarıda strateji en iyi BTC'nin son 20 günde en çok düştüğü çeyrekte (net +0.51R, kazanma %35) ve en kötü en çok yükseldiği çeyrekte (−0.26R).
   - İlk yarıda bu ilişki yok: aynı düşüş çeyreğinde +0.06R. En iyi sonuç orta-yükseliş çeyreğinde (+0.59R).
   - BTC günlük close < EMA50 < EMA200 tanımıyla düşüş, ilk yarıda en KÖTÜ dönem (−0.22R).

3. **Düşüş döneminde strateji rastgele short'ları ve "short açıp tut"u geçiyor mu? Tutarlı biçimde hayır.**
   - (a) Düşüşte daha çok kazanma yalnızca ikinci yarıda var (+0.51 vs +0.03R, p 0.006). İlk yarıda tersi.
   - (b) Edge sorusu: ikinci yarıda düşüşte strateji, aynı anda diğer coinlerde açılan short'lardan iyi (+0.51 vs +0.14R, p 0.027, tek yönlü 0.013). Ama BH'yi de Bonferroni'yi de geçmiyor. İlk yarıda yok (p 0.31). Aynı coinde sonraki 7 günün rastgele short'larına karşı p 0.061. İkincil düşüş tanımıyla iki yarıda da yok (p 0.99 / 0.14).
   - (c) İkinci yarıda strateji "short açıp 5 gün tut"u geçiyor (−0.33R'ye karşı +0.51R, p 0.002). İlk yarıda geçemiyor (+0.06'ya karşı +0.10R).
   - Ek bulgu: rejim ayrımı olmadan Fib A, aynı anda diğer coinlerde açılan short'lardan iki yarıda da iyi (+0.13 vs −0.02R, p 0.033; +0.14 vs −0.08R, p 0.003). Ama aynı coinde sonraki 7 günde rastgele açılan short'lardan iyi değil (+0.04 / +0.08R, p 0.19 / 0.43). Yani avantaj kurulumun zamanlamasından çok **"az önce sert düşmüş coini short'lamak"**tan geliyor gibi.
   - Not: aynı andaki 10 kontrol birbiriyle ilişkili olduğu için bu karşılaştırmadaki p iyimser.

4. **Bağımsızlık düzeltmesinden sonra Fib A hâlâ anlamlı mı? Hayır.**
   - 1188 işlem 660 ayrı güne düşüyor. 268 günde birden fazla sinyal var; bu günler 796 işlemi kapsıyor.
   - Gün kümeli standart hatayla p 0.006'dan **0.043**'e çıkıyor (etkin n ≈ 653). Hafta kümeli p **0.075** (etkin n ≈ 506).
   - Toplam 214 testte Bonferroni eşiği p < 0.000234; çok uzak. Trend filtreli havuz zaten anlamsız (p 0.57).

5. **İkinci yarıda da tutan bir şekil kümesi var mı? Hayır.**
   - Altı kümelemenin (k-means ve DTW, k = 4/6/8) hiçbirinde ilk yarıda seçilen "iyi küme" şansla açıklanamayacak kadar iyi değil: seçim düzeltmeli p 0.24–0.87.
   - İkinci yarıda bu kümeler ya sıradan ya negatif (+0.16, +0.04, +0.14, −0.05, +0.09, +0.01R; perm. p 0.43–0.72). Tüm sinyallerin ortalaması +0.14R.
   - Kazanan ile kaybeden arasında hiçbir kurulum özelliği ayrışmıyor: düşüş büyüklüğü, tepki derinliği, iğne arası mum, iğne uzunlukları, hacim. Tümünde |d| ≤ 0.11, p ≥ 0.11.

### Sonraki testler (çalıştırılmadı, yeni veride)
- **"Sert düşmüş coin" etkisi:** son günlerde sert düşen bir coinde basit, kurulumsuz bir short (ör. Fib A'nın tetiklendiği coinde sabit bir gecikmeyle giriş), Fib A ve aynı andaki diğer coinlerle karşılaştırmalı. Bu veride görüldüğü için burada test edilmedi; önceden kayıtlı olarak yeni veride bakılmalı.
- **İkinci yarıdaki "BTC 20g getirisi alt çeyrek" etkisi** ((b) p 0.027): yalnızca yeni veride, aynı eşikle (−5.0%) tek bir test.
- **k-means k=8 küme 0** (ikinci yarı perm. p 0.034): ilk yarıda seçilmemişti. İkinci yarıda tesadüfen iyi görünen bir küme; öne çıkarılmıyor.
