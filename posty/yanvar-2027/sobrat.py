#!/usr/bin/env python3
"""Собирает новости января 2027 из teksty.py в yandex/<клуб>.json и google/<клуб>.json (формат posty/v_zavod.py).
Картинка – фото позиции прайса Яндекс Бизнеса (витрина tema-mail.github.io/balans-prays-vitrina/ya/<код>-NNN-<отпечаток>.jpg,
тот же файл, что стоит в «Товарах и услугах» карточки). Кнопка Google – страница клуба по виду услуги с utm.
Запуск: python3 posty/yanvar-2027/sobrat.py"""
import json, sys
from pathlib import Path

TUT = Path(__file__).parent
sys.path.insert(0, str(TUT))
from teksty import YANDEX_DATY, GOOGLE_DATY, KLUBY, STRANICA, USLUGI

PRAYS = TUT.parents[1] / "geo/prays/prays-karty-balance.json"
VITRINA = Path.home() / "Sites/balans-prays-vitrina/ya"
URL = "https://tema-mail.github.io/balans-prays-vitrina/ya/"
IMYA = {"imperial": "Balance Империал", "abricosovo": "Balance Абрикосово", "admiral": "Balance Адмирал"}
UTM = "?utm_source=google_maps&utm_medium=organic&utm_campaign=gbp_news&utm_content="


def foto(kod, nazvanie, pr):
    poz = [x for x in pr if x["klub"] == kod]
    n = next(i for i, x in enumerate(poz, 1) if x["nazvanie"] == nazvanie)
    f = sorted(VITRINA.glob(f"{kod}-{n:03d}-*.jpg"))
    assert len(f) == 1, (kod, nazvanie, f)
    return URL + f[0].name, next(x for x in poz if x["nazvanie"] == nazvanie)


def spros(x, gorod):
    if not x.get("chastota"):
        return f"частота «{x['zapros']}» не снималась: услуга из прайса карточки, {gorod}"
    return f"«{x['zapros']}» – {x['chastota']} в месяц, {gorod}, Wordstat 10.12.2026"


def main():
    pr = json.loads(PRAYS.read_text(encoding="utf8"))
    for klub, k in KLUBY.items():
        ya, go = [], []
        spisok = USLUGI[klub]
        assert len(spisok) == 8, klub
        for i, d in enumerate(YANDEX_DATY):
            naz, slug, vid, kl_y, _kl_g, t_y, _t_g = spisok[i]
            kart, x = foto(k["kod"], naz, pr)
            ya.append({"data": d, "kanal": "yandex_biznes", "tema": naz, "slug": f"{klub}-{slug}-yanvar", "zagolovok": "",
                       "tekst": t_y, "kartinki": [kart],
                       "obosnovanie": {
                           "zachem": f"Люди ищут «{x['zapros']}» {k['v_gorode']}. Новость в карточке {IMYA[klub]} первой фразой отвечает, "
                                     f"где проходит «{naz}», с адресом клуба, и ведёт к маршруту: такой ответ берут поиск по картам и Алиса.",
                           "vedyot_na": f"{naz} – {IMYA[klub]}",
                           "ssylka": "карточка клуба на Яндекс Картах",
                           "klyuchi": kl_y,
                           "spros": spros(x, k["gorod"])}})
        for j, d in enumerate(GOOGLE_DATY):
            naz, slug, vid, _kl_y, kl_g, _t_y, t_g = spisok[(j + 4) % 8]
            kart, x = foto(k["kod"], naz, pr)
            s = f"{klub}-{slug}-yanvar-g"
            ssylka = f"https://balance-fit.ru/{k['put']}/{STRANICA[vid]}{UTM}{s}"
            go.append({"data": d, "kanal": "google_karty", "tema": naz, "slug": s, "zagolovok": "",
                       "tekst": t_g, "kartinki": [kart], "ssylka": ssylka,
                       "obosnovanie": {
                           "zachem": f"Под вопрос человека про «{x['zapros']}» {k['v_gorode']} публикация Google-карточки {IMYA[klub]} "
                                     f"отвечает, есть ли «{naz}» и кому подходит, а кнопка ведёт на страницу клуба с расписанием и записью.",
                           "vedyot_na": f"{naz} – страница {IMYA[klub]}",
                           "ssylka": ssylka,
                           "klyuchi": kl_g,
                           "spros": spros(x, k["gorod"])}})
        for papka, posty in (("yandex", ya), ("google", go)):
            f = TUT / papka / f"{klub}.json"
            f.write_text(json.dumps(posty, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
            print(f, len(posty))


if __name__ == "__main__":
    main()
