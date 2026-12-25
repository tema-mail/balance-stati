#!/usr/bin/env python3
"""Перенос январских постов завода на даты и тексты из {yandex,google}/<клуб>.json (Артём 25.12: ритм 5 дней вместо 4).
Дата – функцией завода perenesti; текст – только если в файле другой (публикация, пакет и решение владельцу).
Вышедшее не трогает. Запуск на claude-vps: sudo -u zavod env PYTHONPATH=/opt/zavod/app <venv>/python perenos.py база папка [--dry]"""
import json, shutil, sys, tempfile, time
from pathlib import Path
from engine import db, kalendar, ploshchadki as pl

IMYA = {"abricosovo": "Абрикосово", "imperial": "Империал", "admiral": "Адмирал"}
baza, papka, dry = Path(sys.argv[1]), Path(sys.argv[2]), "--dry" in sys.argv
if dry:
    tmp = Path(tempfile.mkdtemp()) / "zavod.db"; db.kopiya(baza, tmp); baza = tmp
con = db.connect(baza)
s = con.execute("SELECT * FROM sites WHERE slug='balance'").fetchone()
site = {**dict(s), "settings": json.loads(s["settings"] or "{}")}
n = {"дат": 0, "текстов": 0, "на месте": 0}
for f in sorted(papka.glob("*/*.json")):
    for x in json.loads(f.read_text(encoding="utf8")):
        r = con.execute("SELECT p.*, v.id AS plan, v.data AS den FROM publikacii p JOIN plan_vyhoda v ON v.vid='post' AND v.obekt_id=p.id "
                        "WHERE p.site_id=? AND p.ploshchadka=? AND p.tema=?", (s["id"], x["kanal"], f"{IMYA[f.stem]}: {x['tema']}")).fetchone()
        assert r and r["status"] == "zhdyot_da", (f, x["data"], x["tema"])
        if r["den"][:10] != x["data"]:
            kalendar.reshit_vladelec(con, r["plan"], "perenesti", data=x["data"]); n["дат"] += 1
        else: n["на месте"] += 1
        if r["tekst"] != x["tekst"]:
            pk = {**json.loads(r["paket"]), "tekst": x["tekst"]}
            itog = pl.PLOSHCHADKI[x["kanal"]].proverit(con, pk, site, "")
            assert itog["ok"], itog
            j = lambda o: json.dumps(o, ensure_ascii=False)
            a = json.loads(con.execute("SELECT payload FROM approvals WHERE id=?", (r["reshenie_id"],)).fetchone()["payload"])
            a["paket"]["tekst"] = x["tekst"]; a["proverka"] = itog
            con.execute("BEGIN")
            con.execute("UPDATE publikacii SET tekst=?, paket=?, proverka=?, updated=? WHERE id=?", (x["tekst"], j(pk), j(itog), time.time(), r["id"]))
            con.execute("UPDATE approvals SET payload=? WHERE id=?", (j(a), r["reshenie_id"]))
            con.execute("COMMIT"); n["текстов"] += 1
            print("текст:", r["id"], r["tema"])
print(n, "(проба)" if dry else "")
if dry: shutil.rmtree(baza.parent)
