"""Görev 4 step 4: build ../kontrol.html (+ kontrol/claude_kontrol.json, the per-item checklist table).
Inputs: kontrol/grafikler.json, kontrol/sayisal_kontrol.json, kontrol/claude_fvg_notlar.py.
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


def load_notes():
    spec = importlib.util.spec_from_file_location("notlar", os.path.join(KDIR, "claude_fvg_notlar.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.V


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
    for d in data:   # no outcome fields may exist
        assert not set(d) & {"outcome", "R", "R_gross", "exit", "sonuc", "coin", "t", "time"}, d.keys()
    json.dump(rows, open(os.path.join(KDIR, "claude_kontrol.json"), "w"), ensure_ascii=False, indent=1)
    tpl = open(os.path.join(HERE, "pages", "kontrol_template.html"), encoding="utf-8").read()
    html = tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    open(os.path.join(ROOT, "kontrol.html"), "w", encoding="utf-8").write(html)
    print("kontrol.html", len(data), "charts,", len(rows), "checklist rows,", round(len(html) / 1024), "KB")


if __name__ == "__main__":
    build()
