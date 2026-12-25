#!/usr/bin/env python3
"""Проверка новостей 8.02–4.05.2027. Правила поста – из posty/yanvar-2027/proverka.py (не дублируем). Сверх: ритм 5 дней без
разрыва после января, уникальность кусков в 8 слов между собой, с январём и со всеми прошлыми текстами, в один день у клубов
разные услуги, одна услуга клуба в двух каналах – не ближе 10 дней (считая январь). Код 0 – ошибок нет.
Запуск: python3 posty/fevral-may-2027/proverka.py [--bez-seti]"""
import importlib.util, json, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

TUT = Path(__file__).parent
YANV = TUT.parent / "yanvar-2027"


def modul(imya, put):
    s = importlib.util.spec_from_file_location(imya, put)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


PY = modul("proverka_yanvar", YANV / "proverka.py")
SB = modul("sobrat_fevral", TUT / "sobrat.py")
KANALY = (("yandex_biznes", "yandex", SB.YANDEX_DATY), ("google_karty", "google", SB.GOOGLE_DATY))


def main(args):
    set_ = "--bez-seti" not in args
    err, vn, vse, staroe = [], [], [], []
    for kanal, papka, daty in KANALY:
        for klub in PY.IMYA:
            posty = json.loads((TUT / papka / f"{klub}.json").read_text(encoding="utf8"))
            yan = json.loads((YANV / papka / f"{klub}.json").read_text(encoding="utf8"))
            staroe += [(kanal, klub, x) for x in yan]
            if [x["data"] for x in posty] != daty: err.append(f"{kanal} {klub}: даты не те")
            ryad = [date.fromisoformat(x["data"]) for x in yan + posty]
            if any((b - a).days != 5 for a, b in zip(ryad, ryad[1:])): err.append(f"{kanal} {klub}: шаг не 5 дней")
            for pole in ("tema", "slug"):
                if len({x[pole] for x in posty}) != len(posty): err.append(f"{kanal} {klub}: {pole} повторяется")
            pov = {x["tema"] for x in posty} & {x["tema"] for x in yan}
            if pov: err.append(f"{kanal} {klub}: тема уже была в январе {pov}")
            vse += [(kanal, klub, x) for x in posty]
    rl = {k: PY.YP.krasnyy(k) for k in PY.IMYA}
    with ThreadPoolExecutor(12) as ex:
        for e, v in ex.map(lambda z: PY.proverit_post(z[2], z[1], z[0], rl[z[1]], set_), vse):
            err += e; vn += v
    kor = PY.GP.korpus()
    for f in (PY.POSTY / "google").glob("*.json"):
        for x in json.loads(f.read_text(encoding="utf8")): kor |= PY.GP.shingly(x.get("tekst", ""))
    for _, _, x in staroe: kor |= PY.GP.shingly(PY.bez_sushchnostey(x["tekst"]))
    gde = {}
    for kanal, klub, x in vse:
        tag = f"{kanal} {klub} {x['data']} {x['slug']}"
        for s in sorted(PY.GP.shingly(PY.bez_sushchnostey(x["tekst"]))):
            if s in kor: err.append(f"{tag}: фраза из прошлых текстов: {s}")
            if gde.setdefault(s, tag) != tag: err.append(f"{tag}: повтор с {gde[s]}: {s}")
    dni = {}
    for _, _, x in vse: dni.setdefault(x["data"], []).append(x["tema"])
    err += [f"{d}: одинаковые услуги у клубов" for d, t in dni.items() if len(t) != 3 or len(set(t)) != 3]
    vyhod = {}
    for kanal, klub, x in staroe + vse: vyhod.setdefault((klub, x["tema"]), []).append(date.fromisoformat(x["data"]))
    for k, d in vyhod.items():
        d.sort()
        if any((b - a).days < 10 for a, b in zip(d, d[1:])): err.append(f"{k}: каналы ближе 10 дней")
    err += PY.obosnovanie.povtory([(f"{k} {c} {x['data']}", x["obosnovanie"]) for k, c, x in staroe + vse])
    for e in err: print("ОШИБКА", e)
    for v in vn: print("внимание", v)
    dl = [len(x["tekst"]) for _, _, x in vse]
    print(f"новостей {len(vse)}, длины {min(dl)}–{max(dl)}, ошибок {len(err)}, внимание {len(vn)}")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
