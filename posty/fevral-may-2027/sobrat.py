#!/usr/bin/env python3
"""Новости Яндекс и Google Карт Баланса с 8.02 по 4.05.2027 (Артём 25.12: раз в 5 дней по всем филиалам, на сколько хватит).
teksty/<клуб>.md → yandex/<клуб>.json и google/<клуб>.json (формат posty/v_zavod.py). Хватает до мая: столько тем осталось
у Адмирала (17), у Краснодара запас ещё есть. Раздел 0 каждого клуба – только Яндекс (в январе эта услуга вышла лишь в Google).
Услуга i (1–17): Яндекс в слот i, Google в слот (i-1-8)%17 – между каналами 42–43 дня; лагерь попадает в Google под весенние
каникулы, в Яндекс – под лето. Имена позиций с «абонементом» в теме заменены на «клубная карта» (правило Баланса).
Запуск: python3 posty/fevral-may-2027/sobrat.py"""
import importlib.util, json, re, sys
from datetime import date, timedelta
from pathlib import Path

TUT = Path(__file__).parent
YANV = TUT.parent / "yanvar-2027"
_s = importlib.util.spec_from_file_location("sobrat_yanvar", YANV / "sobrat.py")
SY = importlib.util.module_from_spec(_s); _s.loader.exec_module(SY)

SHAG = timedelta(days=5)
YANDEX_DATY = [(date(2027, 2, 8) + SHAG * i).isoformat() for i in range(18)]
GOOGLE_DATY = [(date(2027, 2, 11) + SHAG * i).isoformat() for i in range(17)]
STRANICA = {**SY.STRANICA, "karty": "cards"}


def razobrat(klub):
    out = []
    for kusok in re.split(r"^## ", (TUT / "teksty" / f"{klub}.md").read_text(encoding="utf8"), flags=re.M)[1:]:
        shapka, _, telo = kusok.partition("\n")
        slug, poz, imya, vid = [s.strip() for s in shapka.split("|")]
        klyuchi = {k: [x.strip() for x in v.split(";")] for k, v in re.findall(r"^([YG]): (.+)$", telo, re.M)}
        teksty = {k: v.strip() for k, v in re.findall(r"^=([YG])\n(.*?)(?=^=[YG]\n|\Z)", telo, re.M | re.S)}
        assert set(klyuchi) == set(teksty), (klub, slug)
        out.append(dict(slug=slug, poz=poz, tema=poz if imya == "-" else imya, vid=vid, kl=klyuchi, t=teksty))
    assert len(out) == 18 and "G" not in out[0]["t"] and all(set(x["t"]) == {"Y", "G"} for x in out[1:]), klub
    return out


def main():
    pr = json.loads(SY.PRAYS.read_text(encoding="utf8"))
    for klub, k in SY.KLUBY.items():
        u, ya, go, imya = razobrat(klub), [], [], SY.IMYA[klub]
        for i, d in enumerate(YANDEX_DATY):
            x = u[i]
            kart, p = SY.foto(k["kod"], x["poz"], pr)
            zap = p["zapros"].replace("абонемент в фитнес клуб", "фитнес-клуб, карта").replace("абонемент в бассейн", "бассейн по карте")
            ya.append({"data": d, "kanal": "yandex_biznes", "tema": x["tema"], "slug": f"{klub}-{x['slug']}-2027", "zagolovok": "",
                       "tekst": x["t"]["Y"], "kartinki": [kart],
                       "obosnovanie": {
                           "zachem": f"Люди ищут «{zap}» {k['v_gorode']}. Новость в карточке {imya} первой фразой отвечает, где получить "
                                     f"«{x['tema']}», с адресом клуба, и ведёт к маршруту: такой ответ берут поиск по картам и Алиса.",
                           "vedyot_na": f"{x['tema']} – {imya}", "ssylka": "карточка клуба на Яндекс Картах",
                           "klyuchi": x["kl"]["Y"], "spros": SY.spros(p, k["gorod"])}})
        for j, d in enumerate(GOOGLE_DATY):
            x = u[1 + (j + 8) % 17]
            kart, p = SY.foto(k["kod"], x["poz"], pr)
            zap = p["zapros"].replace("абонемент в фитнес клуб", "фитнес-клуб, карта").replace("абонемент в бассейн", "бассейн по карте")
            s = f"{klub}-{x['slug']}-2027-g"
            ssylka = f"https://balance-fit.ru/{k['put']}/{STRANICA[x['vid']]}{SY.UTM}{s}"
            go.append({"data": d, "kanal": "google_karty", "tema": x["tema"], "slug": s, "zagolovok": "",
                       "tekst": x["t"]["G"], "kartinki": [kart], "ssylka": ssylka,
                       "obosnovanie": {
                           "zachem": f"Под вопрос человека про «{zap}» {k['v_gorode']} публикация Google-карточки {imya} отвечает, "
                                     f"есть ли «{x['tema']}» и кому подходит, а кнопка ведёт на страницу клуба с условиями.",
                           "vedyot_na": f"{x['tema']} – страница {imya}", "ssylka": ssylka,
                           "klyuchi": x["kl"]["G"], "spros": SY.spros(p, k["gorod"])}})
        for papka, posty in (("yandex", ya), ("google", go)):
            (TUT / papka).mkdir(exist_ok=True)
            f = TUT / papka / f"{klub}.json"
            f.write_text(json.dumps(posty, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
            print(f.relative_to(TUT), len(posty), posty[0]["data"], "–", posty[-1]["data"])


if __name__ == "__main__":
    main()
