# Zayıf coin short: Test B kaydı

Bu dal, `.github/workflows/zayif-b.yml` görevinin her gün yazdığı kayıtları tutar. Gerçek işlem yapılmaz, sadece kayıt tutulur.

- Ön kayıt: `backtest/zayif-coin-onkayit.md` (commit `c7aa841`, dal `claude/kor-etiketleme`)
- Kural yorumları ve sabit kod: commit `8a0f08e` (`backtest/zayif.py`, `backtest/zayif_b.py`)
- `zayif/B_sinyal_kaydi.csv`: Her sinyal gününün evreni, zayıflık sırası, trend şartı ve zayıf-5 işareti. Satırlar sadece eklenir, hiç değiştirilmez. Git geçmişi, kaydın ileriye dönük tutulduğunun kanıtıdır.
- `zayif/B_*`: 72 saati dolmuş günlerin sonuçları, her gün baştan hesaplanır. Funding, aylık dosya yayınlanana kadar 0 sayılır.
- Değerlendirme en erken 2027-03-15'te yapılır.
