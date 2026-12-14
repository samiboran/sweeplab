# SHORT-only backtest'ler (Fib, Sweep, 1H FVG) + kör etiketleme

- `rapor.md` — Görev 1: 81 test, stop mesafesi teşhisi (`data/MANIFEST.csv` = `data/MANIFEST_snapshot.csv`)
- `rapor2.md` — Görev 2: Fib A (3R) trend filtresi, kör etiketleme, etiket analizi
- `rapor3.md` — Görev 3: zaman/rejim/şekil kümelenmesi (görselsiz); şekil görselleri şifreli `kumeler_grafik.zip`'te
- Sayfalar (GitHub Pages, repo kökü): `etiketle.html` (kör), `inceleme.html` (sonuçlar görünür, etiketlemeden SONRA)

Yeniden üretmek (Python 3, pandas, numpy, scipy, matplotlib):

```
python3 download_data.py   # data.binance.vision → data/ (2026-11 sonuna kadar sabit anlık görüntü)
python3 verify_data.py     # indirilen dosyalar = MANIFEST_snapshot.csv (satır, ilk/son mum, sha256)
python3 audit.py           # nedensellik denetimi (sinyaller + trend filtresi), 0 uyumsuzluk beklenir
python3 run.py && python3 report.py   # Görev 1 → rapor.md
python3 gorev2.py          # Görev 2 → rapor2.md, ../etiketle.html, ../inceleme.html, ~/.sweeplab_private/kor_anahtar.csv
python3 gorev3.py           # Görev 3 → rapor3.md, kumeler_grafik.zip (şifre ZIP_PW_FILE'a yazılır, repoya değil)
python3 etiket_analiz.py etiketler.json   # etiketle.html'den dışa aktarılan JSON → rapor2.md bölüm 5
```

Veri dosyaları git'e konmaz. Kör setin cevap anahtarı (sinyal_id → coin, zaman, sonuç) **repoda değildir** (Görev 4):
`~/.sweeplab_private/kor_anahtar.csv` (veya `KOR_ANAHTAR=` yolu); repoda yalnızca `etiket/kor_anahtar.sha256` var.
`gorev2.py` anahtarı aynı seed'lerle aynen yeniden üretir; etiketleme bitene kadar açılmamalı.
