#!/usr/bin/env python3
"""Генерации статей Баланса – на Google Диск по направлениям (правило Артёма 19.12.2026).

Берёт готовые картинки статей site/img/<slug>-<N>.jpg, оставляет только генерации
(по строке imgN статьи: «настоящее фото клуба» и «Использовать реальное фото» – живые, их не кладём),
и кладёт в «Маркетинг /Фото генерации/Баланс /Balance <направление>/<Клуб> – <slug>-<N>.jpg».
Уже лежащее не дублирует; если картинку в статье перерисовали (размер другой) – заменяет на Диске.
Картинки Дзена site/img/dzen-* – генерации (проверено глазами 19.12), папка – по теме статьи.

Запуск: python3 na_disk.py [--proba]   (--proba – только показать, что легло бы)
Зовут: publish_due.sh раз в час, kartinki_glm/primenit.py после постановки кадров.
Код выхода: 0 – всё на месте или Диска нет на маке (сказано в выводе), 1 – ошибка записи."""
import os, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
K = Path.home() / "Library/CloudStorage/GoogleDrive-galimov.artem.ruslanovi4@gmail.com/Мой диск/Маркетинг /Фото генерации/Баланс "
KL = {"imperial": "Империал", "abricosovo": "Абрикосово", "admiral": "Адмирал"}
ZHIVOE = ("настоящее фото", "Использовать реальное фото")
NAPR = [  # порядок важен: первое совпадение
 ("Balance бьюти", r"маникюр|макияж|пирсинг|прокол|шугаринг|депиляц|ламинир|миостимул|makeup|pierc|sugar|wax|педикюр|ногт|кутикул|косметолог|чистк\w* лица|уход\w* за лиц|эпиляц|бров|стрижк|челк|чёлк|окрашив|кончик|корни|парикмах|ресниц|manikyur|pedikyur|nogt|kosmetolog|epilyac|brow|eyebrow|haircut|hair|nail|manicure|pedicure|laser|lashes"),
 ("Balance кафе и питание", r"кафе|\bблюд|\bеда\b|\bеду\b|\bеды\b|перекус|протеин|белок|белка|питани|калори|креатин|завтрак|смузи|тарелк|kafe|cafe|food|meal|smoothie|protein|pitanie"),
 ("Balance массаж", r"массаж|миофасц|massazh|massage|lfk|лфк"),
 ("Balance сауна, хаммам и спа", r"саун|хаммам|хамам|\bбан[яиюе]|контрастн|\bспа\b|акватермал|\bдуш|релакс|зон\w* отдыха|sauna|hamam|hammam|\bspa\b|banya|relax"),
 ("Balance бассейн", r"бассейн|плаван|плыв|аква|заплыв|кролем|грудничк|basseyn|bassejn|pool|swim|akva|aqua|plavanie"),
 ("Balance единоборства", r"единоборств|самбо|дзюдо|sambo|judo|карате|каратэ|\bбокс|mma|смешанн|edinoborstv|karate|boxing|martial"),
 ("Balance дети", r"\bдет|\bребён|\bребен|малыш|школьник|мастер-класс|игров|detsk|detej|rebenk|child|kid|toddler"),
 ("Balance групповые программы", r"пилатес|\bйог|растяжк|стретч|шпагат|степ-|\bстеп\b|trx|табат|cycle|сайкл|группов|зумб|танц|pilates|yoga|stretch|rastyazh|shpagat|gruppov|tabata|step|zumba|dance"),
 ("Balance тренажёрный зал", r"тренаж|\bзал|присед|\bжим|\bтяг|станов|гантел|штанг|кардио|\bбег|упражнен|подтяг|планк|гиперэкст|силов|отжим|turnik|zal|gym|dumbbell|barbell|treadmill|kardio|trenazh|squat|press"),
]
DEF = "Balance клуб: ресепшен, карты, праздники"

def napr(*texts):
    for t in texts:
        t = (t or "").lower()
        for name, rx in NAPR:
            if re.search(rx, t): return name
    return DEF



def napr(*texts):
    for t in texts:
        t = (t or "").lower()
        for name, rx in NAPR:
            if re.search(rx, t):
                return name
    return DEF


def stati():
    M = {}
    for f in (ROOT / "stati").glob("*.md"):
        h = f.read_text(encoding="utf8").split("\n---", 1)[0]
        d = dict(l.split(": ", 1) for l in h.splitlines() if ": " in l)
        M[d.get("slug") or re.sub(r"^\d+-", "", f.stem)] = d
    return M


def main(proba):
    if not K.is_dir():
        print(f"Диска нет на маке: {K} – пропуск")
        return 0
    est = {}  # имя файла -> путь на Диске
    for d in K.iterdir():
        if d.is_dir() and d.name.startswith("Balance "):
            for f in d.iterdir():
                est[f.name] = f
    M = stati()
    novye = zameneno = zhivyh = oshibki = 0
    for jpg in sorted((ROOT / "site/img").glob("*-[0-9].jpg")):
        m = re.match(r"(.+)-(\d)$", jpg.stem)
        slug, slot = m.group(1), m.group(2)
        dz = slug.startswith("dzen-")
        a = M.get(slug[5:] if dz else slug)
        if not a or a.get("club") not in KL:
            continue
        img = "" if dz else a.get(f"img{slot}", "")
        if not dz and (not img or img.startswith(ZHIVOE)):
            zhivyh += 1
            continue
        imya = f"{KL[a['club']]} – {jpg.name}"
        cel = est.get(imya)
        if cel and cel.stat().st_size == jpg.stat().st_size:
            continue
        if not cel:
            cel = K / napr(img + " " + a.get(f"alt{slot}", ""), a.get("theme", ""), slug) / imya
        print(("замена " if cel.exists() else "новая  ") + f"{cel.parent.name}/{imya}")
        if proba:
            continue
        try:
            cel.parent.mkdir(exist_ok=True)
            zamena = cel.exists()
            shutil.copy2(jpg, cel)
            if cel.stat().st_size == 0:
                raise OSError("пустой файл")
            zameneno += zamena
            novye += not zamena
        except Exception as e:  # noqa: BLE001
            print(f"ошибка {jpg.name}: {e}")
            oshibki += 1
    print(f"На Диск: новых {novye}, заменено {zameneno}, ошибок {oshibki}; живых пропущено {zhivyh}{' (проба)' if proba else ''}")
    return 1 if oshibki else 0


if __name__ == "__main__":
    sys.exit(main("--proba" in sys.argv))
