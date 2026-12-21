#!/usr/bin/env python3
"""Прайс Balance → файлы загрузки Яндекс Бизнеса («Товары и услуги» → «Загрузить XLS»), по клубу (Артём 21.12.2026).
Колонки – шаблон Яндекса yandex.ru/sprav/templates/price-list-template.xls. Фото – ссылкой на JPG 1000×1000
(Яндекс берёт только JPG/PNG): кладём в витрину tema-mail.github.io/balans-prays-vitrina/ya/<клуб>-NNN.jpg.
  python3 yandex_xls.py            → yandex-zagruzka/<клуб>.xlsx + ~/Sites/balans-prays-vitrina/ya/*.jpg
Загрузка файла СТИРАЕТ прежний прайс карточки – копия старого: yandex-zagruzka/bekap-<дата>/."""
import json, re
from pathlib import Path
from PIL import Image, ImageOps
import openpyxl
from vitrina import kartinki

TUT = Path(__file__).parent
OUT = TUT / "yandex-zagruzka"; FOTO = Path.home() / "Sites/balans-prays-vitrina/ya"
URL = "https://tema-mail.github.io/balans-prays-vitrina/ya/"
SHAPKA = ["Категория", "Название", "Идентификатор", "Описание", "Короткое описание", "Цена", "Фото",
          "Популярный товар", "В наличии", "Количество", "Единицы измерения", "Ссылка"]


def edinica(s):
    m = re.match(r"\s*(\d+)\s+(.+)", s or "")
    return (int(m.group(1)), m.group(2).strip()) if m else ("", (s or "").strip())


def main():
    pr = json.loads((TUT / "prays-karty-balance.json").read_text()); k = kartinki()
    FOTO.mkdir(parents=True, exist_ok=True); OUT.mkdir(exist_ok=True)
    for kod in ("imp", "abr", "adm"):
        poz = [x for x in pr if x["klub"] == kod]
        wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Sheet1"; ws.append(SHAPKA)
        for n, x in enumerate(poz, 1):
            src, seraya = k[(kod, x["nazvanie"])]
            assert not seraya, f"серая картинка: {kod} {x['nazvanie']}"
            assert x["cena"] and len(x["nazvanie"]) <= 250 and len(x["opisanie"]) <= 3000, x["nazvanie"]
            jpg = FOTO / f"{kod}-{n:03d}.jpg"
            im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
            if im.size != (1000, 1000): im = ImageOps.fit(im, (1000, 1000))
            im.save(jpg, "JPEG", quality=88)
            kol, ed = "", ""  # Яндекс берёт единицы только из своего списка («месяц», «занятие» – предупреждение, 21.12); «1 занятие» и так в описании
            ws.append([x["kategoriya"], x["nazvanie"], f"{kod}-{n:03d}", x["opisanie"], x["kratkoe"], int(x["cena"]),
                       URL + jpg.name, "Да" if x.get("populyarnyy") else "Нет", "Да", kol, ed, ""])
        wb.save(OUT / f"{kod}.xlsx"); print(kod, len(poz), "позиций →", OUT / f"{kod}.xlsx")


if __name__ == "__main__":
    main()
