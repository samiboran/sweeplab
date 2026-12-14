## 6. Sonraki testler (çalıştırılmadı)

- Trend filtresi, Fib A'nın yapısıyla çakışıyor. Fib A, tepkinin 0.5'e çıkmasını bekliyor. Bu anda 1h kapanış çoğu zaman 1h EMA50'nin üstüne çıkıyor ve 4h ER bozuluyor. O yüzden sinyallerin yalnızca %6.5'i (77/1188) filtreden geçiyor. Daha gevşek bir trend tanımı (ör. sadece 4h koşulları, 1h koşulu olmadan) ancak **yeni veride** önceden kayıtlı ayrı bir test olarak denenebilir. Bu veride eşik değiştirmek yasak ve yapılmadı.
- Fib A'nın asıl adayı hâlâ filtresiz S1 3R (net +0.139R, p 0.006). Bu, yeni veride (2026-12 sonrası) tek ve önceden kayıtlı bir test olarak izlenmeli.

## 7. Düz Türkçe özet

**Trend filtresi Fib A'yı istatistiksel olarak değiştirdi mi? Hayır.**
- Filtreden yalnızca 77 sinyal geçiyor (1188'in %6.5'i).
- Filtreli grubun net R'si S0/S1/S2 için +0.142 / +0.125 / +0.035. Filtresiz grubunki +0.124 / +0.139 / +0.106. Hiçbir filtreli satır anlamlı değil (p 0.46 / 0.50 / 0.84).
- Filtreli ile elenen gruplar arasında fark yok (fark +0.02 / −0.02 / −0.08R, p 0.92 / 0.94 / 0.68). Yani filtre kötü işlemleri ayıklamıyor; sinyalleri neredeyse rastgele eliyor.
- 77 işlemle yakalanabilecek en küçük etki ≈ 0.57R. Gerçek bir iyileşme olsa bile bu örneklem onu göremez.
- Filtreli kazanma oranı adil bazın altında: %23.4 / %20.8 / %18.2'ye karşı %25.

**Kârın kaynağı.** Bu, önceki raporu düzeltiyor. Filtresiz Fib A S0'da işlem başına katkılar şöyle: hedef +0.80R, stop −0.67R, zaman aşımı +0.05R, funding +0.015R, komisyon −0.065R. Toplam net +0.12R. Sıfır edge'li bir sonuçla (kazanma tam %25) karşılaştırınca brüt fazlalık kabaca eşit üçe bölünüyor:
- biraz fazla hedef isabeti (≈ +0.05R),
- zaman aşımında kârla kapananlar (≈ +0.05R),
- funding (≈ +0.015R).

Önceki rapordaki "kâr çoğunlukla zaman aşımından" ifadesi abartılıydı; doğrusu yarı yarıya. Asıl karşılaştırma, adil baz değil rastgele kontrol olmalı: zaman aşımları adil baz hesabında kayıp sayılıyor ama −1R değiller. Rastgele kontrolde aynı stop ve hedefle net R ≈ −0.03 ile +0.01 arası çıkıyor; Fib A filtresiz S1'de +0.14.

**Hâlâ "sonraki test, yeni veri" mi? Evet.**
- Toplam test sayısı 84 (Bonferroni p < 0.00060). Fib A'nın en iyi satırı bile (p 0.006) bu eşiğin çok uzağında.
- Trend filtresi tabloya bir şey eklemedi.
- Kör etiket sonuçları geldiğinde (bölüm 5) gözünün seçtikleri daha iyi mi, ona bakılacak. Kurala dönüştürülecek her şey de holdout yarısında ve sonra yeni veride test edilecek.
