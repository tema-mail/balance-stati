"""Итоговый прайс Balance для Яндекс Карт (10.12.2026): поля Яндекс Бизнеса по каждой оставленной позиции.
Вход: reshenie.json (ostavit=True), teksty_karty.T. Выход: prays-karty-balance.xlsx (лист на клуб + «что нужно»),
prays-karty-balance.json. Красным – чего нет: цены, подтверждения услуги в клубе, фото."""
import json, re
from collections import Counter
from pathlib import Path
from teksty_karty import T

TUT = Path(__file__).parent
KLUBY = {"imp": "Империал", "abr": "Абрикосово", "adm": "Адмирал"}
STROKA_KLUBA = {
    "imp": "Balance Империал – фитнес-клуб с бассейном и СПА в Краснодаре, ул. Бородинская, 137к2.",
    "abr": "Balance Абрикосово – фитнес-клуб с бассейном и СПА в Краснодаре, ул. Бочарникова, 4Б.",
    "adm": "Balance Адмирал – фитнес-клуб с бассейном в Туапсе, ул. Портовиков, 39/5.",
}
LIMIT = {"nazvanie": 250, "kratkoe": 250, "opisanie": 3000, "cena": 20}
POPULYARNYH = 5  # на клуб: главные разделы клуба, с ценой, по спросу Вордстата
GLAVNYE = {"Клубные карты", "Персональные тренировки", "Массаж", "Плавание для детей", "Детский клуб Balance", "Аквапрограммы"}

FB = "Фотобанки/Баланс Фит/"
KLUB_PAPKA = {"imp": "05_Империал/Фотосессия Империал новое 04.2026/Web",
              "abr": "07_Абрикосово/Фотосессия 26.07.26 Balance_Абрикосово/Web",
              "adm": "06_Адмирал/Balance интерьер"}
TRENERY = {"imp": "Balance Империал", "abr": "Balance Абрикосово", "adm": "Balance Адмирал"}
SPA_OBSHCHIY = ("02_СПА/Balance", "общий кадр СПА – уточнить, в каком клубе снят")
NET_FOTO = (None, "нет фото в фотобанке – нужна съёмка")


def foto(kod, razdel):
    """(папка, пометка). Пометка пустая – кадр клуба есть."""
    t = f"04_Тренеры/{TRENERY[kod]}/"
    if razdel == "Клубные карты": return KLUB_PAPKA[kod], ""
    if razdel == "Персональные тренировки": return t + "ТЗ", ""
    if razdel in ("Групповые программы", "Единоборства"): return t + "ГП", ""
    if razdel == "Пилатес на реформере": return t + "ГП", "реформера в кадре может не быть – проверить"
    if razdel == "Детский клуб Balance": return t + "ДФ", ""
    if razdel == "Аквапрограммы":
        return ("05_Империал/Бассейн/Групповые", "") if kod == "imp" else (t + "ВП", "")
    if razdel == "Плавание для детей":
        return ("05_Империал/Бассейн/Детский Бассейн", "") if kod == "imp" else (t + "ВП", "")
    if razdel in ("Массаж", "Массаж лица"):
        return ("05_Империал/SPA/Массаж", "") if kod == "imp" else SPA_OBSHCHIY
    if razdel == "Душ Шарко":
        return ("05_Империал/SPA/Душ Шарко", "") if kod == "imp" else SPA_OBSHCHIY
    if razdel in ("Стрижки", "Мужские стрижки", "Окрашивание", "Укладки и причёски",
                  "Восстановление волос", "Макияж", "Солярий"):
        return NET_FOTO
    return SPA_OBSHCHIY


def nuzhno(p, foto_pometka):
    """Список (что, красное?)."""
    r = []
    if p["cena"] is None:
        r.append(("нет цены: " + ("ждём цену карты на 1 месяц" if "карты на 1 месяц" in p["status"] else "нужна цена от клуба"), True))
    elif p["status"].endswith("подтвердить"):
        r.append(("цену подтвердить" if "2000" not in p["chto"] else "цена 2000 ₽ временно – точную от клуба", False))
    if p["status"].startswith("есть ли в клубе"):
        r.append(("есть ли эта услуга в клубе?", True))
    if foto_pometka:
        r.append((foto_pometka, foto_pometka.startswith("нет фото")))
    return r


def proverit(z):
    osh = []
    k = (z["klub"], z["nazvanie"])
    for pole, lim in (("nazvanie", 250), ("kratkoe", 250), ("opisanie", 3000)):
        if len(z[pole]) > lim: osh.append(f"{pole} длиннее {lim}: {k}")
    if z["cena"] is not None and (len(str(z["cena"])) > 20 or z["cena"] <= 1): osh.append(f"цена: {k}")
    if re.search(r"[A-Za-z]", z["nazvanie"]): osh.append(f"латиница в названии: {k}")
    tekst = " ".join([z["nazvanie"], z["kratkoe"], z["opisanie"]])
    if "—" in tekst: osh.append(f"длинное тире: {k}")
    if re.search(r"\bот \d[\d ]*(₽|руб)|https?://|www\.|\+7|8 ?\(?9\d\d", tekst): osh.append(f"«от», ссылка или телефон: {k}")
    if re.search(r"\bлеч|избав|похуде|-\d+ ?кг|целлюлит уйд|гарантир", tekst, re.I): osh.append(f"медицинское обещание?: {k}")
    if not z["opisanie"].startswith(z["kratkoe"]): osh.append(f"описание не начинается с краткого: {k}")
    return osh


def sobrat():
    d = [x for x in json.loads((TUT / "reshenie.json").read_text()) if x["ostavit"]]
    vyhod = []
    for p in d:
        nov, kratk, prod = T[p["nazvanie"]]
        papka, fp = foto(p["klub"], p["razdel"])
        z = {"klub": p["klub"], "kategoriya": p["razdel"], "nazvanie": nov or p["nazvanie"],
             "staroe": p["nazvanie"] if nov else "", "cena": p["cena"], "edinica": p["edinica"],
             "kratkoe": kratk, "opisanie": f"{kratk} {prod}\n\n{STROKA_KLUBA[p['klub']]}",
             "foto": (FB + papka) if papka else "", "zapros": p["zapros"], "chastota": p["chastota"],
             "region": "Туапсе" if p["region"] == "1058" else "Краснодар"}
        z["nuzhno"] = nuzhno(p, fp)
        vyhod.append(z)
    for kod in KLUBY:
        s = sorted([z for z in vyhod if z["klub"] == kod and z["cena"] is not None and z["kategoriya"] in GLAVNYE],
                   key=lambda z: -(z["chastota"] or 0))
        top = {id(z) for z in s[:POPULYARNYH]}
        for z in vyhod:
            if z["klub"] == kod: z["populyarnyy"] = id(z) in top
    return vyhod


def xlsx(vyhod, put):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    KR, ZH, ZL = (PatternFill("solid", fgColor=c) for c in ("FFC7CE", "FFEB9C", "C6EFCE"))
    wb = Workbook(); wb.remove(wb.active)
    shapka = ["Категория", "Название (≤250)", "Цена, ₽", "Единица", "Короткое описание (≤250)",
              "Описание (≤3000, видно 250)", "Популярный", "В наличии", "Фото – папка фотобанка",
              "Что нужно", "Запрос Вордстата", "Частота", "Знаков: назв. / кратк. / опис.", "Было названием"]
    for kod, imya in KLUBY.items():
        ws = wb.create_sheet(imya)
        ws.append(shapka)
        for c in ws[1]: c.font = Font(bold=True); c.alignment = Alignment(wrap_text=True, vertical="top")
        for z in [z for z in vyhod if z["klub"] == kod]:
            nz = z["nuzhno"]
            ws.append([z["kategoriya"], z["nazvanie"], z["cena"] if z["cena"] is not None else "НЕТ ЦЕНЫ",
                       z["edinica"], z["kratkoe"], z["opisanie"], "да" if z["populyarnyy"] else "",
                       "да", z["foto"] or "НЕТ ФОТО", "; ".join(t for t, _ in nz) or "готово",
                       z["zapros"], z["chastota"], f"{len(z['nazvanie'])} / {len(z['kratkoe'])} / {len(z['opisanie'])}",
                       z["staroe"]])
            r = ws.max_row
            for c in ws[r]: c.alignment = Alignment(wrap_text=True, vertical="top")
            if z["cena"] is None: ws.cell(r, 3).fill = KR
            if not z["foto"]: ws.cell(r, 9).fill = KR
            elif any("общий кадр" in t or "реформера" in t for t, _ in nz): ws.cell(r, 9).fill = ZH
            ws.cell(r, 10).fill = KR if any(k for _, k in nz) else (ZH if nz else ZL)
            if any("есть ли" in t for t, _ in nz):
                for col in (1, 2): ws.cell(r, col).fill = KR
        for col, w in zip("ABCDEFGHIJKLMN", (18, 40, 11, 12, 50, 70, 10, 9, 40, 40, 24, 9, 14, 30)):
            ws.column_dimensions[col].width = w
        ws.freeze_panes = "C2"
    ws = wb.create_sheet("Что нужно", 0)
    ws.append(["Что нужно", "Клуб", "Сколько позиций", "Позиции"])
    for c in ws[1]: c.font = Font(bold=True)
    sv = {}
    for z in vyhod:
        for t, kr in z["nuzhno"]:
            klyuch = re.sub(r"^нет цены: .*карты.*", "нет цены: ждём цену карты на 1 месяц", t)
            sv.setdefault((klyuch, kr, KLUBY[z["klub"]]), []).append(z["nazvanie"])
    for (t, kr, kl), sp in sorted(sv.items(), key=lambda a: (not a[0][1], a[0][0], a[0][2])):
        ws.append([t, kl, len(sp), "; ".join(sp)])
        ws.cell(ws.max_row, 1).fill = KR if kr else ZH
    for col, w in zip("ABCD", (48, 14, 10, 120)): ws.column_dimensions[col].width = w
    wb.save(put)


def main():
    vyhod = sobrat()
    osh = [o for z in vyhod for o in proverit(z)]
    xlsx(vyhod, TUT / "prays-karty-balance.xlsx")
    (TUT / "prays-karty-balance.json").write_text(json.dumps(vyhod, ensure_ascii=False, indent=1))
    print("позиций:", len(vyhod), dict(Counter(KLUBY[z["klub"]] for z in vyhod)))
    print("с ценой:", sum(z["cena"] is not None for z in vyhod), "без цены:", sum(z["cena"] is None for z in vyhod))
    print("красное:", sum(any(k for _, k in z["nuzhno"]) for z in vyhod), "нет фото:", sum(not z["foto"] for z in vyhod))
    print("макс. знаков: назв", max(len(z["nazvanie"]) for z in vyhod), "кратк", max(len(z["kratkoe"]) for z in vyhod),
          "опис", max(len(z["opisanie"]) for z in vyhod))
    print("ошибок проверки:", len(osh)); [print(" ", o) for o in osh]
    return 1 if osh else 0


if __name__ == "__main__":
    raise SystemExit(main())
