#!/usr/bin/env python3
"""Разворачивает короткие строки сцен s0–s3 в cap1–3, alt0–3, img0–3.

Строка в шапке статьи: `s1: женщина пьёт воду после массажа @ 26-spa`
(файл исходника – из refs/3d/<club>/, без .jpg). Запуск: python3 razvernut.py stati/NNN-*.md
"""
import re
import sys

KLUB = {"abricosovo": ("Абрикосово", "Краснодар"),
        "imperial": ("Империал", "Краснодар"),
        "admiral": ("Адмирал", "Туапсе")}
ODEZHDA = {"spa": "обычная одежда или халат", "fit": "обычная спортивная одежда"}


def prompt(scene, club, src, wide, odezhda):
    kadr = "широкий горизонтальный кадр 16:9" if wide else "горизонтальный кадр 4:3"
    return ("Отредактируй эту реальную фотографию фитнес-клуба: добавь в кадр сцену – "
            f"{scene}. Интерьер, оборудование, свет и ракурс исходника сохрани. Люди вымышленные, "
            f"естественные лица и позы, правильная анатомия рук и ног, {odezhda}, репортажный "
            f"реалистичный снимок, {kadr}. Без текста, надписей, цифр и логотипов. "
            f"Исходник: refs/3d/{club}/{src}.jpg")


def main(path):
    s = open(path, encoding="utf-8").read()
    club = re.search(r"^club: (\w+)", s, re.M).group(1)
    name, city = KLUB[club]
    od = ODEZHDA["spa" if re.search(r"^cta: spa", s, re.M) else "fit"]
    out = {}
    for i in range(4):
        m = re.search(rf"^s{i}: (.+?) @ (\S+)\s*$", s, re.M)
        if not m:
            sys.exit(f"{path}: нет строки s{i}")
        scene, src = m.group(1).strip(), m.group(2)
        cap = scene[0].upper() + scene[1:]
        if i:
            out[f"cap{i}"] = f"{cap}, Balance {name}"
        out[f"alt{i}"] = f"{cap}, клуб Balance {name}, {city}"
        out[f"img{i}"] = prompt(scene, club, src, i > 0, od)
    lines = ([f"cap{i}: {out[f'cap{i}']}" for i in (1, 2, 3)]
             + [f"alt{i}: {out[f'alt{i}']}" for i in range(4)]
             + [f"img{i}: {out[f'img{i}']}" for i in range(4)])
    s = re.sub(r"^s0: .*\n(?:s[123]: .*\n){3}", "\n".join(lines) + "\n", s, count=1, flags=re.M)
    open(path, "w", encoding="utf-8").write(s)
    print("OK", path)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
