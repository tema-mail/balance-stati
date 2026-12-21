#!/usr/bin/env python3
"""Прайс Balance → файлы загрузки Яндекс Бизнеса («Товары и услуги» → «Загрузить XLS»), по клубу (Артём 21.12.2026).
Колонки – шаблон Яндекса yandex.ru/sprav/templates/price-list-template.xls. Фото – ссылкой на JPG 1000×1000
(Яндекс берёт только JPG/PNG): кладём в витрину tema-mail.github.io/balans-prays-vitrina/ya/<клуб>-NNN.jpg.
  python3 yandex_xls.py            → yandex-zagruzka/<клуб>.xlsx + ~/Sites/balans-prays-vitrina/ya/*.jpg
Загрузка файла СТИРАЕТ прежний прайс карточки – копия старого: yandex-zagruzka/bekap-<дата>/."""
import hashlib, io, json, re
from pathlib import Path
from PIL import Image, ImageOps
import openpyxl
from vitrina import kartinki

TUT = Path(__file__).parent
OUT = TUT / "yandex-zagruzka"; FOTO = Path.home() / "Sites/balans-prays-vitrina/ya"
URL = "https://tema-mail.github.io/balans-prays-vitrina/ya/"
SHAPKA = ["Категория", "Название", "Идентификатор", "Описание", "Короткое описание", "Цена", "Фото",
          "Популярный товар", "В наличии", "Количество", "Единицы измерения", "Ссылка"]


# Старые позиции карточки, которых нет в нашем прайсе: оставляем со старой ценой, фото и текстом,
# чтобы клиент не потерял услуги при замене прайса (21.12.2026). Фото – ссылка Яндекса из бэкапа.
DOBAVIT = {
    "imp": [("Дети", "Продлёнка", "Продлёнка для детей 6–10 лет с питанием, с 13:00 до 17:00", "Дети 6–10 лет, с питанием"),
            ("Дети", "Фитнес-няня", "Фитнес-няня для малышей от 6 месяцев", "Дети от 6 месяцев"),
            ("BalanceVIP", "фитнес-карта", "BalanceVIP – безлимитная карта на 12 месяцев", "12 месяцев, привилегии")],
    "abr": [("Детский фитнес 0,3+", "ПРОДЛЁНКА", "Продлёнка для детей 6–10 лет с питанием", "Дети 6–10 лет, с питанием"),
            ("Детский фитнес 0,3+", "МИНИ САД", "Мини-сад для детей 2–5 лет с питанием", "Дети 2–5 лет, с питанием"),
            ("Детский фитнес 0,3+", "ФИТНЕС-НЯНЯ", "Фитнес-няня для малышей от 6 месяцев", "Дети от 6 месяцев")],
}
KAT_DOB = {"BalanceVIP": "Клубные карты"}


def starye(kod):
    """Строки старых позиций из бэкапа: [(категория, название, описание, кратко, цена, фото)]."""
    ws = openpyxl.load_workbook(OUT / "bekap-2112" / f"bekap-{kod}.xlsx").active
    rows = [r for r in ws.iter_rows(min_row=2, values_only=True) if r[2]]
    out = []
    for kat, nach, imya, kr in DOBAVIT.get(kod, []):
        r = next(r for r in rows if r[1] == kat and str(r[2]).startswith(nach))
        assert r[7] and r[5], r
        out.append((KAT_DOB.get(kat, "Детский клуб Balance"), imya, (r[3] or "").strip()[:3000], kr, int(r[7]), r[5]))
    return out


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
            im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
            if im.size != (1000, 1000): im = ImageOps.fit(im, (1000, 1000))
            buf = io.BytesIO(); im.save(buf, "JPEG", quality=88)
            # отпечаток в имени: перерисовали картинку – новый адрес, иначе Яндекс берёт старую по тому же URL (21.12)
            jpg = FOTO / f"{kod}-{n:03d}-{hashlib.md5(buf.getvalue()).hexdigest()[:8]}.jpg"
            for st in FOTO.glob(f"{kod}-{n:03d}-*.jpg"):  # старые имена без отпечатка не трогаем: на них уже ссылается загруженный прайс
                if st != jpg: st.unlink()
            jpg.write_bytes(buf.getvalue())
            kol, ed = "", ""  # Яндекс берёт единицы только из своего списка («месяц», «занятие» – предупреждение, 21.12); «1 занятие» и так в описании
            ws.append([x["kategoriya"], x["nazvanie"], f"{kod}-{n:03d}", x["opisanie"], x["kratkoe"], int(x["cena"]),
                       URL + jpg.name, "Да" if x.get("populyarnyy") else "Нет", "Да", kol, ed, ""])
        for m, (kat, imya, op, kr, cena, foto) in enumerate(starye(kod), 1):
            ws.append([kat, imya, f"{kod}-st{m}", op, kr, cena, foto, "Нет", "Да", "", "", ""])
        wb.save(OUT / f"{kod}.xlsx"); print(kod, ws.max_row - 1, "позиций →", OUT / f"{kod}.xlsx")


if __name__ == "__main__":
    main()
