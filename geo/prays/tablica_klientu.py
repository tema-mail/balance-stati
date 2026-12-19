"""Таблица услуг и цен Balance для заказчика (14.12.2026): правят, убирают, добавляют – потом возвращают нам.
Без нашей кухни (частоты, пометки, файлы картинок). Вызывает vitrina.py; можно и отдельно:
python3 tablica_klientu.py <файл.xlsx>"""
import json, sys
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

TUT = Path(__file__).parent
KLUBY = {"imp": ("Империал", "Краснодар, ул. Бородинская, 137к2"),
         "abr": ("Абрикосово", "Краснодар, ул. Бочарникова, 4Б"),
         "adm": ("Адмирал", "Туапсе, ул. Портовиков, 39/5")}
SHAPKA = [("№", 5), ("Раздел", 18), ("Название услуги\n(до 250 знаков)", 34), ("Цена, ₽", 14), ("За что\n(сеанс, месяц…)", 15),
          ("Короткое описание\n(видно в карточке, до 250)", 46), ("Полное описание\n(до 3000)", 70),
          ("Оставить?\nДа / Убрать", 12), ("Ваши правки и комментарии", 40)]
ZAL = {k: PatternFill("solid", fgColor=c) for k, c in
       (("shapka", "1F1F1F"), ("razdel", "E9F5B8"), ("net", "FFC7CE"), ("pravki", "FFF7D6"))}
TONK = Border(*(Side(style="thin", color="D0D0D0"),) * 4)
VERH = Alignment(wrap_text=True, vertical="top")


def shapka(ws, kolonki):
    for i, (t, w) in enumerate(kolonki, 1):
        c = ws.cell(row=1, column=i, value=t)
        c.font, c.fill = Font(bold=True, color="FFFFFF"), ZAL["shapka"]
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[c.column_letter].width = w
    ws.row_dimensions[1].height = 44
    ws.freeze_panes = "C2"


def sobrat(put):
    pr = json.loads((TUT / "prays-karty-balance.json").read_text())
    wb = Workbook()
    ins = wb.active; ins.title = "Как заполнить"
    bez = sum(1 for x in pr if not x["cena"])
    for r, t in enumerate([
        "Balance – услуги и цены для карточек клубов на Яндекс Картах",
        "",
        f"В таблице {len(pr)} услуг: по листу на каждый клуб. Так они будут стоять в разделе «Товары и услуги» карточки клуба.",
        "1. Проверьте названия, цены и описания. Исправляйте прямо в ячейках или пишите правку в колонку «Ваши правки и комментарии».",
        (f"2. Где написано «Дописать цену» (красная ячейка), впишите цену. Таких услуг {bez}. Без цены Яндекс не показывает услугу." if bez else "2. Цены внесены по вашей таблице от 16.12 – проверьте их."),
        "3. Если услуги нет в клубе или её не нужно показывать – поставьте «Убрать» в колонке «Оставить?».",
        "4. Новые услуги добавьте на лист «Добавить услугу».",
        "5. Цена – одно число в рублях, без «от». Название – до 250 знаков, короткое описание – до 250, полное – до 3000.",
        "",
        "Готовую таблицу пришлите нам – мы внесём всё в карточки клубов."], 1):
        c = ins.cell(row=r, column=1, value=t); c.alignment = Alignment(wrap_text=True)
        if r == 1: c.font = Font(bold=True, size=14)
    ins.column_dimensions["A"].width = 120
    da = DataValidation(type="list", formula1='"Да,Убрать"', allow_blank=True)
    for kod, (imya, adr) in KLUBY.items():
        ws = wb.create_sheet(imya); shapka(ws, SHAPKA); ws.add_data_validation(da)
        r, n, kat = 2, 0, None
        for x in (x for x in pr if x["klub"] == kod):
            if x["kategoriya"] != kat:
                kat = x["kategoriya"]
                c = ws.cell(row=r, column=1, value=kat); c.font, c.fill = Font(bold=True), ZAL["razdel"]
                for k in range(2, len(SHAPKA) + 1): ws.cell(row=r, column=k).fill = ZAL["razdel"]
                ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=len(SHAPKA)); r += 1
            n += 1
            dop = x["opisanie"]
            vals = [n, kat, x["nazvanie"], x["cena"] or "Дописать цену", x["edinica"] or "", x["kratkoe"], dop, "Да", ""]
            for k, v in enumerate(vals, 1):
                c = ws.cell(row=r, column=k, value=v); c.alignment, c.border = VERH, TONK
            if not x["cena"]:
                c = ws.cell(row=r, column=4); c.fill, c.font = ZAL["net"], Font(bold=True, color="C00000")
            else:
                ws.cell(row=r, column=4).number_format = "# ##0"
            ws.cell(row=r, column=9).fill = ZAL["pravki"]
            da.add(ws.cell(row=r, column=8))
            r += 1
        ws.cell(row=r + 1, column=3, value=f"Balance {imya} – {adr}").font = Font(italic=True, color="808080")
    ws = wb.create_sheet("Добавить услугу")
    dob = [("Клуб", 16), ("Раздел", 20), ("Название услуги\n(до 250 знаков)", 36), ("Цена, ₽", 14), ("За что\n(сеанс, месяц…)", 15),
           ("Описание\n(что входит, для кого, сколько длится)", 70), ("Комментарий", 36)]
    shapka(ws, dob)
    dk = DataValidation(type="list", formula1='"' + ",".join(v[0] for v in KLUBY.values()) + '"', allow_blank=True)
    ws.add_data_validation(dk)
    for r in range(2, 42):
        for k in range(1, len(dob) + 1):
            c = ws.cell(row=r, column=k); c.border, c.alignment = TONK, VERH
        dk.add(ws.cell(row=r, column=1))
    wb.save(put)
    return len(pr), bez


if __name__ == "__main__":
    print(sobrat(sys.argv[1]))
