#!/usr/bin/env python3
"""Сторис ЯК Баланса v2 (Артём 21.12.2026): живые кадры с людьми, плашка по направлению, без звезды.
  python3 sobrat_storis.py nabor <клуб>   – v2/<клуб>/nabor.json + img/ (кадр: gen/ → готовый кадр прайса → настоящий)
  python3 sobrat_storis.py spisok          – что чем заполнено, по всем клубам
Рендер – render.mjs (флаг bez_zvezdy), вход v2/<клуб>/, выход v2/<клуб>/out/<история>/NN.jpg."""
import json, re, shutil, sys
from pathlib import Path
from PIL import Image, ImageOps

TUT = Path(__file__).resolve().parent
GEN2 = TUT.parent / "prays/kartinki/gen2"
sys.path.insert(0, str(TUT.parent / "prays"))
from kartinki_podpisi import CVETA
from gen_prays_gpt import FB

KL = {"imperial": "imp", "abricosovo": "abr", "admiral": "adm"}
# цвет плашки истории – по направлению (Артём 19.12): фитнес красный, вода синий, дети зелёный, спа тёмно-синий
CVET = {"kak-projti": "spa", "bassejn": "basseyn", "zal": "fitnes", "gruppovye": "fitnes", "sajkl": "fitnes", "karty": "fitnes",
        "svo": "fitnes", "deti": "deti", "spa": "spa", "massazh": "spa", "kafe": "olivkovyy"}
# готовые живые кадры прайса этого же клуба (Артём 19.12: «где подходит – бери, новое не рисуй»)
IMPA = "FB:05_Империал/Бассейн/Групповые/"
GOTOVO = {
    "imp": {"gruppovye-2": "imp-yoga", "gruppovye-4": "imp-boks", "gruppovye-5": "imp-step", "deti-4": "imp-shkola",
            "karty-2": "imp-bezlimit", "karty-3": "imp-dnevnaya", "svo-2": "imp-korporativ"},
    "abr": {"zal-4": "abr-funkc", "gruppovye-2": "abr-reformer", "gruppovye-4": IMPA + "ALX03749.jpg", "gruppovye-5": "abr-step",
            "deti-2": "abr-detklub", "deti-4": "abr-shkola", "karty-2": "abr-3mes", "karty-3": "abr-dnevnaya", "svo-2": "abr-korporativ"},
    "adm": {"zal-3": "adm-dnevnaya", "zal-4": "adm-krossfit", "zal-5": "adm-lfk", "gruppovye-3": "adm-yoga", "gruppovye-4": "adm-akva",
            "gruppovye-5": "adm-silovaya", "deti-2": "adm-tancy", "deti-4": "adm-lager", "karty-2": "adm-bezlimit",
            "karty-3": "adm-3mes", "svo-2": "adm-korporativ"},
}


def meta(klub):
    """Название кружка, кнопка и ссылка – из vylozhit.md первой отрисовки."""
    m = {}
    for r in (TUT / klub / "vylozhit.md").read_text().splitlines():
        x = re.match(r"\d+\. \*\*(.+?)\*\* \(\d+ сл\.\) – кнопка «(.+?)» → (\S+)", r)
        if x: m[re.search(r"utm_campaign=\w+-([\w-]+)", x.group(3)).group(1)] = {"nazvanie": x.group(1), "knopka": x.group(2), "ssylka": x.group(3)}
    return m


def istochnik(klub, sid, n, sl):
    k = KL[klub]; key = f"{sid}-{n}"
    g = TUT / "gen" / f"{k}-{key}.png"
    if g.exists(): return g, "новый кадр"
    v = GOTOVO[k].get(key)
    if v: return (FB / v[3:] if v.startswith("FB:") else GEN2 / f"{v}.png"), f"кадр прайса {Path(v).stem}"
    if sl.get("foto"): return TUT / klub / sl["foto"], "настоящий"
    return None, "цвет"


def nabor(klub):
    n = json.loads((TUT / klub / "nabor.json").read_text())
    d = TUT / "v2" / klub; (d / "img").mkdir(parents=True, exist_ok=True)
    if not (d / "brend").exists(): shutil.copytree(TUT / klub / "brend", d / "brend")
    n["brend"]["cvet"].update(CVETA); n["bez_zvezdy"] = True
    mt = meta(klub); stroki = []
    for s in n["storis"]:
        s["cvet"] = CVET[s["id"]]; s.update(mt.get(s["id"], {}))
        for i, sl in enumerate(s["slajdy"], 1):
            src, chto = istochnik(klub, s["id"], i, sl)
            if src:
                out = d / "img" / f"{s['id']}-{i}.jpg"
                if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
                    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB"); im.thumbnail((1700, 1700)); im.save(out, quality=90)
                sl["foto"] = f"img/{s['id']}-{i}.jpg"
                sl["fokus"] = "center 40%" if chto != "настоящий" else sl.get("fokus", "center")
            stroki.append(f"{s['id']}-{i}\t{chto}\t{sl.get('zagolovok','')}")
    (d / "nabor.json").write_text(json.dumps(n, ensure_ascii=False, indent=1))
    return stroki


if __name__ == "__main__":
    kom = sys.argv[1]
    if kom == "nabor":
        for r in nabor(sys.argv[2]): pass
        print("набор:", sys.argv[2])
    elif kom == "spisok":
        from collections import Counter
        for kl in KL:
            st = nabor(kl); c = Counter(r.split("\t")[1].split(" ")[0] for r in st)
            print(kl, len(st), dict(c))
