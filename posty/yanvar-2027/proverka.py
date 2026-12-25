#!/usr/bin/env python3
"""Проверка новостей Яндекс и Google Карт Баланса на январь 2027 (posty/yanvar-2027/{yandex,google}/<клуб>.json). Код 0 – ошибок нет.
Правила площадок, красный список Баланса и слой студии завода – из posty/yandex/proverka.py и posty/google/proverka.py
(их не дублируем). Отличия от них: картинка – фото позиции прайса с витрины balans-prays-vitrina (решение Артёма 25.12:
«услуги и фото из Яндекс Карт»), даты января раз в 4 дня. Сверх их: ни одного куска в 8 слов, общего между любыми двумя
январскими текстами и с прошлыми текстами (Яндекс, Google, Дзен, статьи) – уникальность; одна услуга у клуба в двух каналах –
не ближе 10 дней; в один день у клубов разные услуги.
Запуск: python3 posty/yanvar-2027/proverka.py [--bez-seti]"""
import importlib.util, json, re, subprocess, sys
from datetime import date
from itertools import combinations
from pathlib import Path

TUT = Path(__file__).parent
POSTY = TUT.parent
sys.path.insert(0, str(POSTY))
sys.path.insert(0, str(TUT))
import obosnovanie
from teksty import YANDEX_DATY, GOOGLE_DATY


def modul(imya, put):
    spec = importlib.util.spec_from_file_location(imya, put)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


YP = modul("proverka_yandex", POSTY / "yandex/proverka.py")
GP = modul("proverka_google", POSTY / "google/proverka.py")
IMYA = YP.IMYA
URL_IMG = "https://tema-mail.github.io/balans-prays-vitrina/ya/"
VITRINA = Path.home() / "Sites/balans-prays-vitrina/ya"


# Название клуба, адрес и название услуги повторяем нарочно: одинаковые NAP и имя услуги – сигнал для карт и нейросетей.
# Перед сверкой кусков в 8 слов эти фразы вырезаются, всё остальное должно быть своим.
SUSHCHNOSTI = [
    r"(?:в |при )?(?:фитнес-клубе |клубе )?Balance (?:Империал|Абрикосово|Адмирал)",
    r"(?:в )?Детск\w+ клуб\w* Balance(?: при)?",
    r"(?:на )?(?:ул\. )?Бородинск\w+, 137к2", r"(?:на )?(?:ул\. )?Бочарникова, 4Б", r"(?:на )?(?:ул\. )?Портовиков, 39/5",
    r"(?:в )?(?:Краснодаре|Туапсе)",
    r"для детей [35]–(?:7|14) лет",
]


def bez_sushchnostey(t):
    for rx in SUSHCHNOSTI:
        t = re.sub(rx, " ", t)
    return t


def kod(url, follow=False):
    cmd = ["curl", "-sI", "-o", "/dev/null", "-w", "%{http_code}", "--max-time", "20", url]
    if follow: cmd.insert(1, "-L")
    r = subprocess.run(cmd, capture_output=True, text=True)
    return int(r.stdout[-3:]) if r.stdout[-3:].isdigit() else r.stdout or r.stderr


def proverit_post(x, klub, kanal, rl, set_):
    err, vn = [], []
    t, tag = x.get("tekst") or "", f"{kanal} {klub} {x.get('data')}"
    if x.get("kanal") != kanal: err.append(f"{tag}: канал {x.get('kanal')}")
    if x.get("zagolovok") != "": err.append(f"{tag}: заголовок должен быть пустой строкой")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", x.get("slug") or "") or not x["slug"].startswith(klub + "-"):
        err.append(f"{tag}: slug не латиница-через-дефис с кодом клуба")
    dl = (500, 1000) if kanal == "yandex_biznes" else (500, 900)
    if not dl[0] <= len(t) <= dl[1]: err.append(f"{tag}: {len(t)} знаков, нужно {dl[0]}–{dl[1]}")
    abz = [a for a in t.split("\n\n") if a.strip()]
    if not 3 <= len(abz) <= 5: err.append(f"{tag}: абзацев {len(abz)}, нужно 3–5")
    if IMYA[klub] not in t: err.append(f"{tag}: нет названия «{IMYA[klub]}»")
    if kanal == "yandex_biznes" and "маршрут" not in abz[-1].lower(): err.append(f"{tag}: в конце нет маршрута")
    if kanal == "google_karty" and not t.rstrip().endswith(GP.KONEC): err.append(f"{tag}: конец не «{GP.KONEC}»")
    if "—" in t: err.append(f"{tag}: длинное тире")
    if re.search(r"\.\.\.|…", t): err.append(f"{tag}: многоточие")
    if re.search(r"₽|\bруб|\bот \d", t): err.append(f"{tag}: похоже на цену")
    slop = YP.SLOP if kanal == "yandex_biznes" else GP.SLOP
    if re.search(slop, t): err.append(f"{tag}: штамп «{re.search(slop, t).group(0)}»")
    pravila = YP.ZAPRETY_KART + YP.SVOI if kanal == "yandex_biznes" else GP.ZAPRETY_KART + GP.SVOI
    for rx, pr in pravila:
        m = re.search(rx, t)
        if m: err.append(f"{tag}: {pr} («{m.group(0)[:40]}»)")
    for rx, isk, ur, pr in rl:
        try:
            m = re.search(rx, t)
        except re.error:
            vn.append(f"красный список: не разобрался регэксп {rx[:40]}")
            continue
        if m and not (isk and re.search(isk, t)):
            (err if ur == "STOP" else vn).append(f"{tag}: красный список ({ur}): {pr} («{m.group(0)}»)")
    for s in obosnovanie.oshibki(x.get("obosnovanie"), t): err.append(f"{tag}: {s}")
    k = x.get("kartinki") or []
    if len(k) != 1: err.append(f"{tag}: картинок {len(k)}, нужна одна")
    for u in k:
        fn = u.rsplit("/", 1)[-1]
        if not u.startswith(URL_IMG): err.append(f"{tag}: картинка не с витрины прайса: {u}")
        if not (VITRINA / fn).exists(): err.append(f"{tag}: нет файла витрины {fn}")
        if set_ and kod(u) != 200: err.append(f"{tag}: {fn} отвечает {kod(u)}")
    if kanal == "google_karty":
        s = x.get("ssylka") or ""
        if not (s.startswith("https://balance-fit.ru/") and s.endswith(GP.UTM + x["slug"])):
            err.append(f"{tag}: кнопка не страница balance-fit.ru с utm и slug: {s}")
        if (x.get("obosnovanie") or {}).get("ssylka") != s: err.append(f"{tag}: ssylka обоснования не равна кнопке")
        if set_:
            c = kod(s.split("?")[0])
            if c != 200: err.append(f"{tag}: страница кнопки отвечает {c}")
    return err, vn


def main(args):
    set_ = "--bez-seti" not in args
    err, vn, vse = [], [], []
    for kanal, papka, daty in (("yandex_biznes", "yandex", YANDEX_DATY), ("google_karty", "google", GOOGLE_DATY)):
        for klub in IMYA:
            posty = json.loads((TUT / papka / f"{klub}.json").read_text(encoding="utf8"))
            if [x["data"] for x in posty] != daty: err.append(f"{kanal} {klub}: даты {[x['data'] for x in posty]}")
            if len({x["tema"] for x in posty}) != len(posty): err.append(f"{kanal} {klub}: тема повторяется")
            if len({x["slug"] for x in posty}) != len(posty): err.append(f"{kanal} {klub}: slug повторяется")
            rl = YP.krasnyy(klub)
            for x in posty:
                e, v = proverit_post(x, klub, kanal, rl, set_)
                err += e; vn += v
                vse.append((kanal, klub, x))
    # уникальность: 8 слов подряд не совпадают ни между январскими текстами, ни с прошлыми
    kor = GP.korpus()
    for f in (POSTY / "google").glob("*.json"):
        for x in json.loads(f.read_text(encoding="utf8")):
            kor |= GP.shingly(x.get("tekst", ""))
    sh = {id(x): GP.shingly(bez_sushchnostey(x["tekst"])) for _, _, x in vse}
    for kanal, klub, x in vse:
        p = sorted(sh[id(x)] & kor)
        if p: err.append(f"{kanal} {klub} {x['data']}: фразы из прошлых текстов: {p[:2]}")
    for (k1, c1, a), (k2, c2, b) in combinations(vse, 2):
        p = sorted(sh[id(a)] & sh[id(b)])
        if p: err.append(f"повтор фразы {k1} {c1} {a['data']} и {k2} {c2} {b['data']}: {p[:2]}")
    # в один день у клубов разные услуги; одна услуга у клуба в двух каналах – не ближе 10 дней
    po_dnyam = {}
    for kanal, klub, x in vse:
        po_dnyam.setdefault(x["data"], []).append(x["tema"])
    for d, temy in po_dnyam.items():
        if len(set(temy)) != len(temy): err.append(f"{d}: одинаковые услуги у клубов {temy}")
    for (k1, c1, a), (k2, c2, b) in combinations(vse, 2):
        if c1 == c2 and k1 != k2 and a["tema"] == b["tema"]:
            r = abs((date.fromisoformat(a["data"]) - date.fromisoformat(b["data"])).days)
            if r < 10: err.append(f"{c1}: «{a['tema']}» в Яндексе и Google через {r} дн.")
    for s in obosnovanie.povtory([(f"{k} {c} {x['data']}", x["obosnovanie"]) for k, c, x in vse]):
        err.append(s)
    for e in err: print("ОШИБКА", e)
    for v in vn: print("внимание", v)
    dl = [len(x["tekst"]) for _, _, x in vse]
    print(f"новостей {len(vse)} (Яндекс {sum(k == 'yandex_biznes' for k, _, _ in vse)}, Google {sum(k == 'google_karty' for k, _, _ in vse)}), "
          f"длины {min(dl)}–{max(dl)}, ошибок {len(err)}, внимание {len(vn)}")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
