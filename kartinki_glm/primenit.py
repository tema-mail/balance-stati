#!/usr/bin/env python3
"""Ставит нарисованные картинки в статьи 66–95: png → site/img/<slug>-<i>.jpg (ширина 1600),
старые кадры – в kartinki_glm/staroe/, в шапке статьи – img/alt/cap по сценам из plan.py.
Запуск: python3 kartinki_glm/primenit.py [номера] – без номеров только 127+ (старые опубликованы, не трогаем). Статью без всех 4 готовых кадров не трогает."""
import re, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from plan import PLAN, shablon

D = Path(__file__).resolve().parent
ROOT = D.parent
KLUB = {"abricosovo": ("Balance Абрикосово", "Краснодар"), "imperial": ("Balance Империал", "Краснодар"),
        "admiral": ("Balance Адмирал", "Туапсе")}


def podpis(scena: str) -> str:
    s = re.sub(r"\s+\d+(–\d+)? лет", "", scena)          # возраст в подписи не нужен
    return s[0].upper() + s[1:]


def main():
    (D / "staroe").mkdir(exist_ok=True)
    gotovo = 0
    nomera = {int(x) for x in sys.argv[1:]} or {n for n in PLAN if n >= 127}
    for n, (slug, kadry) in sorted(PLAN.items()):
        if n not in nomera:
            continue
        png = [D / "out" / f"{slug}-{i}.png" for i in range(4)]
        if not all(p.exists() for p in png):
            print("ждёт кадров:", n, slug)
            continue
        md = next((ROOT / "stati").glob(f"{n}-*.md"))
        t = md.read_text()
        klub, gorod = KLUB[re.search(r"^club: (\w+)", t, re.M).group(1)]
        for i, p in enumerate(png):
            jpg = ROOT / "site" / "img" / f"{slug}-{i}.jpg"
            if jpg.exists() and not (D / "staroe" / jpg.name).exists():
                shutil.copy2(jpg, D / "staroe" / jpg.name)
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82", "--resampleWidth", "1600",
                            str(p), "--out", str(jpg)], check=True, capture_output=True)
            ref, scena = kadry[i]
            t = re.sub(rf"^img{i}: .*$", f"img{i}: {shablon(scena, i)} Исходник: {ref}", t, count=1, flags=re.M)
            t = re.sub(rf"^alt{i}: .*$", f"alt{i}: {podpis(scena)}, клуб {klub}, {gorod}", t, count=1, flags=re.M)
            if i:
                t = re.sub(rf"^cap{i}: .*$", f"cap{i}: {podpis(scena)}, {klub}", t, count=1, flags=re.M)
        md.write_text(t)
        gotovo += 1
    print("статей с новыми картинками:", gotovo)
    if gotovo:  # генерации сразу на Google Диск по направлениям (Артём 19.12.2026)
        subprocess.run([sys.executable, str(ROOT / "na_disk.py")])


if __name__ == "__main__":
    main()
