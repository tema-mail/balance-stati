"""Картинки позиций прайса Balance для Яндекс Карт (11.12.2026).
python3 kartinki.py podgotovit <папка>  – по kartinki_plan_src.txt собирает <папка>/img + nabor.json для позиций, у которых ещё нет картинки;
python3 kartinki.py prinyat <папка>     – копирует out/<id>/01.jpg в kartinki/<клуб>/<id>.jpg и дописывает kartinki/spisok.tsv.
Рендер – на claude-vps: node ~/render-geo/prays-imperial/karty.mjs <папка> (шаблон foto-plashka, 1000×1000)."""
import json, os, sys, shutil, pathlib
from PIL import Image, ImageOps
from kartinki_podpisi import P, CVET

TUT = pathlib.Path(__file__).parent
FB = pathlib.Path.home() / "Library/CloudStorage/GoogleDrive-galimov.artem.ruslanovi4@gmail.com/Мой диск/Deford   Студия/Клиентская папка/Фотобанки/Баланс Фит"
LISTY = pathlib.Path("/private/tmp/claude-502/s/903919840122/scratchpad/vse/l")
KLUB = {"imp": ("Империал", "imperial"), "abr": ("Абрикосово", "abricosovo"), "adm": ("Адмирал", "admiral")}
SPISOK = TUT / "kartinki/spisok.tsv"  # id, клуб, название, файл фотобанка


def plan():
    out = []
    for l in (TUT / "kartinki_plan_src.txt").read_text().splitlines():
        if l.strip() and not l.startswith("#"):
            kl, naz, ref, fok, pom = (l.split("|") + [""] * 5)[:5]
            out.append(dict(klub=kl, naz=naz, ref=ref, fokus=fok or "center 45%", pometka=pom))
    return out


def gotovye():
    if not SPISOK.exists(): return set()
    return {tuple(r.split("\t")[1:3]) for r in SPISOK.read_text().splitlines() if r}


def put_po_ssylke(ref):
    lst, n = ref.split(":")
    return dict(l.split("\t") for l in (LISTY / f"{lst}.jpg.txt").read_text().splitlines())[n]


def podgotovit(papka):
    papka = pathlib.Path(papka); (papka / "img").mkdir(parents=True, exist_ok=True)
    v = {(z["klub"], z["nazvanie"]): z for z in json.loads((TUT / "prays-karty-balance.json").read_text())}
    est = gotovye()
    nabor = json.loads((TUT / "kartinki/imperial/nabor.json").read_text()); nabor["storis"] = []
    nomer = {k: 100 for k in KLUB}
    for p in plan():
        if p["ref"] == "нет" or (p["klub"], p["naz"]) in est: continue
        nomer[p["klub"]] += 1
        id_ = f"{p['klub']}-{nomer[p['klub']]}"
        put = put_po_ssylke(p["ref"])
        if os.environ.get("TOLKO_GOTOVYE"):
            if not (papka / "img" / f"{id_}.jpg").exists(): continue
        else:
          im = ImageOps.exif_transpose(Image.open(FB / put)).convert("RGB"); im.thumbnail((1600, 1600))
          im.save(papka / "img" / f"{id_}.jpg", quality=90)
        z, t = P[p["naz"]]
        nabor["storis"].append({"id": id_, "cvet": CVET.get(v[(p["klub"], p["naz"])]["kategoriya"], "olivkovyy"),
                                "_klub": p["klub"], "_naz": p["naz"], "_foto": put,
                                "slajdy": [{"foto": f"img/{id_}.jpg", "fokus": p["fokus"], "plashka": 25,
                                            "metka": KLUB[p["klub"]][0], "zagolovok": z, "tekst": t}]})
    (papka / "nabor.json").write_text(json.dumps(nabor, ensure_ascii=False, indent=1))
    print("на отрисовку:", len(nabor["storis"]))


def prinyat(papka, krome=()):
    papka = pathlib.Path(papka)
    nabor = json.loads((papka / "nabor.json").read_text())
    stroki = []
    for s in nabor["storis"]:
        if s["id"] in krome: continue
        d = TUT / "kartinki" / KLUB[s["_klub"]][1]; d.mkdir(parents=True, exist_ok=True)
        shutil.copy(papka / "out" / s["id"] / "01.jpg", d / f"{s['id']}.jpg")
        stroki.append("\t".join([s["id"], s["_klub"], s["_naz"], s["_foto"]]))
    with SPISOK.open("a") as f: f.write("\n".join(stroki) + "\n")
    print("принято:", len(stroki))


if __name__ == "__main__":
    {"podgotovit": lambda: podgotovit(sys.argv[2]), "prinyat": lambda: prinyat(sys.argv[2], sys.argv[3:])}[sys.argv[1]]()
