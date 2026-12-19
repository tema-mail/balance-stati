#!/usr/bin/env python3
"""Перерисовка карточек прайса Баланса по решениям 19.12.2026: без звезды, цвет плашки по направлению, новые подписи карт,
новые кадры из kartinki/gen2 (gen_prays_gpt.py) вместо старых там, где Артём сказал «перерисуй».
  python3 perekras.py podgotovit <клуб> <папка>   – <папка>/img + nabor.json для всех позиций клуба
  (рендер – на claude-vps: node prays-imperial/karty.mjs <папка>, как раньше)
  python3 perekras.py sobrat <клуб> <папка-с-out>  – карточки в kartinki/v2/<клуб>/<id>.jpg + лист kartinki/v2/<клуб>.tsv
Старые карточки и kartinki/spisok.tsv не трогает: подмена – после «ок» Артёма."""
import csv, json, sys, shutil, subprocess
from pathlib import Path
from PIL import Image, ImageOps
from kartinki_podpisi import P, CVETA, CVET2, CVET_POZ
from gen_prays_gpt import J, FB

TUT = Path(__file__).parent
KLUB = {"imp": ("Империал", "imperial"), "abr": ("Абрикосово", "abricosovo"), "adm": ("Адмирал", "admiral")}
IMPA = "FB:05_Империал/Бассейн/Групповые/"
# Готовые кадры другого клуба вместо новой генерации (Артём 19.12: «где подходит – бери, не рисуй новое»)
POVTOR = {("abr", "Йога в группе для начинающих"): "kartinki/gen2/imp-yoga.png",
          ("abr", "Стретчинг и растяжка в группе"): "kartinki/gen2/imp-stretching.png",
          ("abr", "Секция бокса для детей 5–14 лет"): "kartinki/gen2/imp-boks-deti.png",
          ("abr", "Каратэ для детей 5–14 лет"): "kartinki/gen/karate.jpg",
          ("abr", "Секция самбо для детей 5–14 лет"): "kartinki/gen/sambo.jpg",
          ("abr", "Аквааэробика в бассейне"): IMPA + "ALX03749.jpg",
          ("abr", "Аквааэробика с нудлами"): IMPA + "ALX03721.jpg",
          ("abr", "Силовая аквааэробика"): IMPA + "ALX03759.jpg",
          ("adm", "Пилатес в группе"): "kartinki/gen2/abr-pilates.png",
          ("adm", "Корпоративный фитнес в Туапсе"): "kartinki/gen2/abr-korporativ.png"}  # пока свой кадр не сгенерирован
NOVYE_ID = {"Корпоративный фитнес": "200"}  # позиции, добавленные 19.12: id <клуб>-200…


def fokus_plana():
    f = {}
    for r in (TUT / "kartinki_plan_src.txt").read_text().splitlines():
        c = r.split("|")
        if len(c) >= 4 and c[0] in KLUB: f[(c[0], c[1])] = c[3] or "center 40%"
    return f


def podgotovit(kl, papka):
    papka = Path(papka); (papka / "img").mkdir(parents=True, exist_ok=True)
    pr = [z for z in json.loads((TUT / "prays-karty-balance.json").read_text()) if z["klub"] == kl]
    sp = {(r[1], r[2]): (r[0], r[3]) for r in csv.reader((TUT / "kartinki/spisok.tsv").open(), delimiter="\t")}
    gen2 = {(v[0], v[1]): s for s, v in J.items() if (TUT / "kartinki/gen2" / f"{s}.png").exists()}
    fk = fokus_plana()
    nabor = json.loads((TUT / "kartinki/imperial/nabor.json").read_text())
    nabor["brend"]["cvet"].update(CVETA); nabor["bez_zvezdy"] = True; nabor["storis"] = []
    for z in pr:
        naz = z["nazvanie"]; staroe = z.get("staroe") or naz
        if (kl, naz) in sp: id_, kadr = sp[(kl, naz)]
        else: id_, kadr = f"{kl}-{next(v for k, v in NOVYE_ID.items() if naz.startswith(k))}", ""
        if (kl, naz) in gen2: src, kadr, fokus = TUT / "kartinki/gen2" / f"{gen2[(kl, naz)]}.png", f"ЗАМЕНА:{gen2[(kl, naz)]}", "center 45%"
        elif (kl, naz) in POVTOR:
            pv = POVTOR[(kl, naz)]
            src = FB / pv[3:] if pv.startswith("FB:") else TUT / pv
            kadr, fokus = f"ЗАМЕНА:повтор {Path(pv).stem}", "center 45%"
            if not src.exists(): print("нет кадра для повтора (ждёт генерации):", naz, pv); continue
        elif kadr.startswith("СГЕНЕРИРОВАНО:"): src, fokus = TUT / "kartinki/gen" / f"{kadr.split(':')[1]}.jpg", "center 45%"
        elif kadr: src, fokus = FB / kadr, fk.get((kl, naz)) or fk.get((kl, staroe)) or "center 40%"
        else: print("нет кадра (ждёт генерации):", naz); continue
        fn = f"{id_}-z.jpg" if kadr.startswith("ЗАМЕНА") else f"{id_}.jpg"  # новый кадр – своё имя, иначе возьмётся старый из кэша
        out = papka / "img" / fn
        if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:  # перерисованный кадр новее кэша – берём новый
            subprocess.run(["cat", str(src)], stdout=subprocess.DEVNULL, timeout=90, check=True)  # Диск: не ждём вечно
            im = ImageOps.exif_transpose(Image.open(src)).convert("RGB"); im.thumbnail((1600, 1600)); im.save(out, quality=90)
        zg, tk = P.get(naz) or P[staroe]
        cv = CVET_POZ.get(naz) or CVET2.get(z["kategoriya"], "spa")
        nabor["storis"].append({"id": id_, "cvet": cv, "_naz": naz, "_kadr": kadr,
                                "slajdy": [{"foto": f"img/{fn}", "fokus": fokus, "plashka": 25,
                                            "metka": KLUB[kl][0], "zagolovok": zg, "tekst": tk}]})
    (papka / "nabor.json").write_text(json.dumps(nabor, ensure_ascii=False, indent=1))
    print("на отрисовку:", len(nabor["storis"]), "из них новых кадров:", sum(s["_kadr"].startswith("ЗАМЕНА") for s in nabor["storis"]))


def sobrat(kl, papka):
    papka = Path(papka); nabor = json.loads((papka / "nabor.json").read_text())
    dv = TUT / "kartinki/v2" / KLUB[kl][1]; dv.mkdir(parents=True, exist_ok=True)
    stroki = []
    for s in nabor["storis"]:
        shutil.copy(papka / "out" / s["id"] / "01.jpg", dv / f"{s['id']}.jpg")
        stroki.append("\t".join([s["id"], kl, s["_naz"], s["_kadr"]]))
    (TUT / "kartinki/v2" / f"{kl}.tsv").write_text("\n".join(stroki) + "\n")
    print("карточек:", len(stroki), "→", dv)


def prinyat(kl, _=None):
    """Карточки kartinki/v2/<клуб> → kartinki/<клуб> (старые – в истории git), строки клуба в kartinki/spisok.tsv – из v2/<клуб>.tsv."""
    st = [r.split("\t") for r in (TUT / "kartinki/v2" / f"{kl}.tsv").read_text().splitlines() if r]
    for id_, *_ in st: shutil.copy(TUT / "kartinki/v2" / KLUB[kl][1] / f"{id_}.jpg", TUT / "kartinki" / KLUB[kl][1] / f"{id_}.jpg")
    f = TUT / "kartinki/spisok.tsv"
    novye = {(r[1], r[2]): r for r in st}
    vse = [r.split("\t") for r in f.read_text().splitlines() if r]
    vse = [novye.pop((r[1], r[2]), r) for r in vse] + list(novye.values())
    f.write_text("\n".join("\t".join(r) for r in vse) + "\n")
    print("принято:", len(st), "карточек клуба", kl)


def stranica(kl, papka):
    """Просмотр карточек клуба для Артёма: <папка>/index.html + img/*.webp, новые кадры помечены."""
    import html
    papka = Path(papka); (papka / "img").mkdir(parents=True, exist_ok=True)
    pr = {z["nazvanie"]: z for z in json.loads((TUT / "prays-karty-balance.json").read_text()) if z["klub"] == kl}
    st = [r.split("\t") for r in (TUT / "kartinki/v2" / f"{kl}.tsv").read_text().splitlines() if r]
    telo, kat, novyh = [], None, 0
    for n, (id_, _, naz, kadr) in enumerate(st, 1):
        z = pr[naz]; nov = kadr.startswith("ЗАМЕНА"); novyh += nov
        im = Image.open(TUT / "kartinki/v2" / KLUB[kl][1] / f"{id_}.jpg"); im.thumbnail((700, 700))
        im.save(papka / "img" / f"{id_}.webp", "WEBP", quality=82)
        if z["kategoriya"] != kat:
            if kat: telo.append("</div>")
            kat = z["kategoriya"]; telo.append(f"<h2>{html.escape(kat)}</h2><div class=g>")
        metka = "<b class=nov>Новая картинка</b>" if nov else "<b>Перекрашена</b>"
        telo.append(f'<figure><img src="img/{id_}.webp" loading="lazy" alt=""><figcaption>{n}. {html.escape(naz)} {metka}</figcaption></figure>')
    telo.append("</div>")
    (papka / "index.html").write_text(f"""<!DOCTYPE html><html lang=ru><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<meta name=robots content="noindex,nofollow"><title>Balance {KLUB[kl][0]} – новые карточки</title><style>
body{{margin:0;background:#0b0b0b;color:#eee;font:15px/1.45 -apple-system,system-ui,sans-serif;padding:20px}}h1{{font-size:24px}}h2{{margin:28px 0 10px;font-size:19px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}}figure{{margin:0}}img{{width:100%;border-radius:10px;display:block}}
figcaption{{margin-top:6px;color:#bbb}}figcaption b{{display:inline-block;font-size:12px;padding:1px 7px;border-radius:99px;background:#333;color:#ccc;font-weight:500}}
figcaption b.nov{{background:#c3e900;color:#000}}</style></head><body>
<h1>Balance {KLUB[kl][0]} – карточки прайса после правок</h1><p>{len(st)} карточек: новых картинок {novyh}, остальные перекрашены по направлениям, без звезды, с новыми подписями карт.</p>
{"".join(telo)}</body></html>""")
    print("страница:", papka / "index.html", "карточек:", len(st), "новых:", novyh)


if __name__ == "__main__":
    {"podgotovit": podgotovit, "sobrat": sobrat, "stranica": stranica, "prinyat": prinyat}[sys.argv[1]](*sys.argv[2:4])
