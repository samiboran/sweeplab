"""Görev 4 step 4: build ../kontrol.html (+ kontrol/claude_kontrol.json, the per-item checklist table).
Inputs: kontrol/grafikler.json, kontrol/sayisal_kontrol.json, kontrol/claude_fvg_notlar.py;
Görev 7 "dip tuzağı" block: kontrol/dip_grafikler.json, dip_sayisal.json, claude_dip_notlar.py;
Görev 7 E6 "yavaş dip" block: kontrol/ydip_grafikler.json, ydip_sayisal.json, claude_ydip_notlar.py.
Block order FVG, Fib, DIP, YDIP: new blocks are appended so positions saved on a phone stay valid.
No outcome and no coin/date goes into the page."""
import importlib.util
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KDIR = os.path.join(HERE, "kontrol")
ROOT = os.path.dirname(HERE)
SEED = 4041
FVG_ITEMS = {
    "1": "4h bağlam: son kapanmış 4h close < 4h EMA50",
    "2": "1h: 3. mum close < 1h EMA50",
    "3": "gerçek boşluk: 1. mum low > 3. mum high",
    "4": "boşluk < 0.3×ATR",
    "5": "giriş boşluk ortasında, retest oldu",
    "6": "stop +1 ATR, hedef −3 ATR",
    "7": "genel benzerlik (referans şema)",
}


DIP_ITEMS = {
    "1": "1. dip fractal w=5", "2": "2. iğne 4–24 mum, kesin altında", "3": "geri alım ≤2 mum",
    "4": "tepki ≤30 mum, iğneden sonra dokunma", "5": "ret kapanışı seviyenin altında", "6": "2. iğnenin altına inilmedi",
    "7": "4h short", "8": "1h short", "9": "stop/hedef", "10": "genel benzerlik",
}
YDIP_ITEMS = {
    "1": "1. dip fractal w=5", "2": "2. iğne 4–24 mum, kesin altında", "3": "geri alım ≤2 mum",
    "4": "FVG dolmamış, ≥0.05×ATR", "5": "FVG'ye ilk dokunuş, iğneden ≤30 mum", "6": "dokunuşa kadar iğnenin altına inilmedi",
    "7": "4h + 1h short filtresi", "8": "düşüş hızı (yavaş mı?)", "9": "en büyük tek mum",
    "10": "genel: yavaş düşüş + hafif çift dip mi?",
}
SEED_DIP, SEED_YDIP = 7172, 7576


def load_notes(name="claude_fvg_notlar.py"):
    spec = importlib.util.spec_from_file_location("notlar", os.path.join(KDIR, name))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.V


def block(typ, gf, sf, nf, items_, rows):
    charts = json.load(open(os.path.join(KDIR, gf)))
    num = json.load(open(os.path.join(KDIR, sf)))
    V = load_notes(nf)
    out = []
    for ch in charts:
        sid, n = ch["id"], num[ch["id"]]
        genel, why, notes = V[sid]
        its = []
        for k, name in items_.items():
            karar, note = (genel, why) if k == "10" else notes.get(k, ("uyuyor", ""))
            sn = n["sayisal"].get(k)
            its.append(dict(madde=f"{k}. {name}", karar=karar, **({"not": note} if note and k != "10" else {}), sayisal=sn))
            rows.append(dict(sinyal_id=sid, tur=typ, grup=n["grup"], madde=f"{k}. {name}", claude=karar, not_=note,
                             sayisal=None if sn is None else ("uyuyor" if sn["ok"] else "uymuyor"),
                             sayisal_deger=None if sn is None else sn["deger"]))
        page = {k: v for k, v in ch.items() if k not in ("extra", "grup", "lines", "gap_atr")}
        page["rv"] = dict(grup=n["grup"], neden=n.get("neden", ""), sayisal=n["sayisal"], claude=dict(genel=genel, neden=why, maddeler=its))
        out.append(page)
    return out


def build():
    charts = json.load(open(os.path.join(KDIR, "grafikler.json")))
    num = json.load(open(os.path.join(KDIR, "sayisal_kontrol.json")))
    V = load_notes()
    rows, data = [], []
    for ch in charts:
        sid, n = ch["id"], num[ch["id"]]
        rv = dict(grup=n["grup"], neden=n["neden"], sayisal=n["sayisal"], claude=None)
        if ch["typ"] == "FVG":
            genel, why, notes = V[sid]
            items = []
            for k, name in FVG_ITEMS.items():
                if k == "7":
                    karar, note = genel, why
                else:
                    karar, note = notes.get(k, ("uyuyor", ""))
                s = n["sayisal"].get(k)
                items.append(dict(madde=f"{k}. {name}", karar=karar, not_=note, sayisal=s))
                rows.append(dict(sinyal_id=sid, grup=n["grup"], madde=f"{k}. {name}", claude=karar, not_=note,
                                 sayisal=None if s is None else ("uyuyor" if s["ok"] else "uymuyor"),
                                 sayisal_deger=None if s is None else s["deger"]))
            rv["claude"] = dict(genel=genel, neden=why,
                                maddeler=[dict(madde=i["madde"], karar=i["karar"], **({"not": i["not_"]} if i["not_"] else {}),
                                               sayisal=i["sayisal"]) for i in items])
        page = {k: v for k, v in ch.items() if k not in ("extra", "grup", "lines", "gap_atr")}
        page["rv"] = rv
        data.append(page)
    # order: FVG block then Fib block, near misses mixed in (fixed seed), group hidden until reveal
    rng = np.random.default_rng(SEED)
    fv = [d for d in data if d["typ"] == "FVG"]
    fb = [d for d in data if d["typ"] != "FVG"]
    data = [fv[j] for j in rng.permutation(len(fv))] + [fb[j] for j in rng.permutation(len(fb))]
    for typ, gf, sf, nf, items_, seed in (("DIP", "dip_grafikler.json", "dip_sayisal.json", "claude_dip_notlar.py", DIP_ITEMS, SEED_DIP),
                                           ("YDIP", "ydip_grafikler.json", "ydip_sayisal.json", "claude_ydip_notlar.py", YDIP_ITEMS, SEED_YDIP)):
        blk = block(typ, gf, sf, nf, items_, rows)
        r2 = np.random.default_rng(seed)
        data += [blk[j] for j in r2.permutation(len(blk))]
    for d in data:   # no outcome fields may exist
        assert not set(d) & {"outcome", "R", "R_gross", "exit", "sonuc", "coin", "t", "time"}, d.keys()
    json.dump(rows, open(os.path.join(KDIR, "claude_kontrol.json"), "w"), ensure_ascii=False, indent=1)
    tpl = open(os.path.join(HERE, "pages", "kontrol_template.html"), encoding="utf-8").read()
    html = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    open(os.path.join(ROOT, "kontrol.html"), "w", encoding="utf-8").write(html)
    print("kontrol.html", len(data), "charts,", len(rows), "checklist rows,", round(len(html) / 1024), "KB")


if __name__ == "__main__":
    build()
