"""Сборка черновика прайса Balance для Яндекс Карт: позиции по клубам, единицы, проверки, XLSX.
Запуск: python3 sobrat.py  →  prays-balance-chernovik.xlsx, prays-balance.json, отчёт в stdout.
Правило дробления – skills/geo-karty/references/pravila.md п. 9 (Артём 07.12.2026).
Поля Яндекса: название до 250, категория, точная цена, единица («1 сеанс», «60 мин», «1 мес»),
описание до 3000 (видно 250). Позиция без цены не публикуется."""
import json, re, sys
from pathlib import Path
from spa_dannye import IMPERIAL, ABRICOSOVO
from fitnes_dannye import FITNES, KARTA_1M

TUT = Path(__file__).parent
KLUBY = {"imp": "Империал", "abr": "Абрикосово", "adm": "Адмирал"}
PAKET = {0: "1 сеанс", 1: "абонемент на 5 сеансов", 2: "абонемент на 10 сеансов"}


def minuty(d):
    return d.replace("мин", "минут").replace("минутут", "минут") if d else ""


# Единицы цены по разделам спа: (разовая, пакет, слово для «Курс из …»). Нет в словаре – «сеанс».
ED_SPA = {
    "Косметология": ("1 процедура", "{} процедур", "процедур"),
    "Аппаратная косметология": ("1 процедура", "{} процедур", "процедур"),
    "Пилинг лица": ("1 процедура", "{} процедур", "процедур"),
    "Массаж лица": ("1 процедура", "{} процедур", "процедур"),
    "Маникюр": ("1 процедура", None, None),
    "Педикюр": ("1 процедура", None, None),
    "Ногти: дополнительно": ("1 услуга", None, None),
    "Макияж": ("1 процедура", None, None),
    "Брови и ресницы": ("1 процедура", None, None),
    "Восстановление волос": ("1 процедура", None, None),
    "Стрижки": ("1 стрижка", None, None),
    "Мужские стрижки": ("1 стрижка", None, None),
    "Окрашивание": ("1 услуга", None, None),
    "Укладки и причёски": ("1 услуга", None, None),
    "Массаж": ("1 сеанс", "{} сеансов", "сеансов"),
    "Уход за телом": ("1 сеанс", None, None),
    "Душ Шарко": ("1 сеанс", None, None),
    "Вакуумно-роликовый массаж": ("1 сеанс", "{} сеансов", "сеансов"),
    "Акваторнадо": ("1 сеанс", "{} сеансов", "сеансов"),
    "Миостимуляция": ("1 сеанс", None, None),
    "Лазерная эпиляция": ("1 процедура", "{} процедур", "процедур"),
}


def spa_pozicii(tekst, klub, istochnik):
    out = []
    for s in tekst.strip().splitlines():
        razdel, imya, dl, ceny, opis, flag = (s.split("|") + [""] * 6)[:6]
        ceny = [c.strip() for c in ceny.split(";")]
        base = f"{imya} {minuty(dl)}".strip() if dl else imya
        ne_pust = [c for c in ceny if c]
        mnogo = len(ne_pust) > 1
        epil = "эпиляц" in imya.lower()
        for i, c in enumerate(ceny):
            if not c and i > 0:
                continue
            nazv = f"{base} – {PAKET[i]}" if mnogo else base
            if epil:
                nazv = nazv.replace("1 сеанс", "1 процедура").replace("10 сеансов", "10 процедур").replace("5 сеансов", "5 процедур")
            if razdel == "Солярий":
                m = re.search(r"абонемент (\d+) минут", nazv)
                ed = f"{m.group(1)} минут" if m else "1 минута"
            elif razdel == "Спа-программы":
                ed = "1 программа"
            elif razdel == "Шугаринг и воск":
                ed = "1 зона"
            else:
                ed0, edn, kurs = ED_SPA.get(razdel, ("1 сеанс", "{} сеансов", "сеансов"))
                ed = ed0 if i == 0 else edn.format(5 * i)
            opisanie = opis
            if i > 0 and kurs:
                opisanie = (opis + " " if opis else "") + f"Курс из {5 * i} {kurs}."
            out.append(dict(klub=klub, razdel=razdel, nazvanie=nazv, opisanie=opisanie, edinica=ed,
                            cena=int(c) if c else None, istochnik=istochnik,
                            status="подтвердить" if flag else "готово", chto=flag))
    return out


def edinica_fitnes(razdel, nazvanie):
    n = nazvanie.lower()
    if razdel == "Клубные карты":
        if "12 месяцев" in nazvanie: return "12 месяцев"
        if "6 месяцев" in nazvanie: return "6 месяцев"
        if "3 месяца" in nazvanie: return "3 месяца"
        if "гостевой" in n or "1 день" in n: return "1 день"
        return "1 месяц"
    if razdel in ("Групповые программы", "Аквапрограммы", "Единоборства"):
        return "1 месяц"
    if razdel == "Персональные тренировки":
        return "1 тренировка"
    if razdel in ("Пилатес на реформере", "Плавание для детей"):
        return "1 занятие"
    if razdel == "Фитнес-диагностика":
        return "1 диагностика"
    if "– месяц" in nazvanie: return "1 месяц"
    if "– неделя" in nazvanie: return "1 неделя"
    if "день рождения" in n: return "1 праздник"
    if "семейная" in n: return "1 тренировка"
    return "1 занятие"


def fitnes_pozicii():
    out = []
    for s in FITNES.strip().splitlines():
        razdel, imya, opis, kluby, cena, ist, chto = (s.split("|") + [""] * 7)[:7]
        ceny = {}
        if "=" in cena and not cena.startswith("="):
            ceny = {k: int(v) for k, v in (p.split("=") for p in cena.split(","))}
        for k in kluby.split(","):
            kod, vopros = k.rstrip("?"), k.endswith("?")
            c = ceny.get(kod) if ceny else (int(cena) if cena.isdigit() else None)
            if cena == "=карта1м":
                c = KARTA_1M.get(kod)
                status = "подтвердить" if c else "ждём цену карты на 1 месяц"
            elif c is None:
                status = "нужна цена"
            else:
                status = "подтвердить"
            if vopros:
                status = "есть ли в клубе? " + status
            if kod not in ceny and ceny and cena != "=карта1м":
                c = None
            out.append(dict(klub=kod, razdel=razdel, nazvanie=imya, opisanie=opis,
                            edinica=edinica_fitnes(razdel, imya), cena=c,
                            istochnik=ist if c else "", status=status, chto=chto))
    return out


LAT = re.compile(r"[A-Za-z]")
def proverit(pozicii):
    oshibki, vidim = [], set()
    for p in pozicii:
        kl = (p["klub"], p["nazvanie"])
        if kl in vidim:
            oshibki.append(f"дубль названия: {kl}")
        vidim.add(kl)
        if len(p["nazvanie"]) > 250: oshibki.append(f"название длиннее 250: {kl}")
        if len(p["opisanie"]) > 3000: oshibki.append(f"описание длиннее 3000: {kl}")
        if not p["opisanie"]: oshibki.append(f"пустое описание: {kl}")
        if not p["edinica"]: oshibki.append(f"нет единицы: {kl}")
        if LAT.search(p["nazvanie"]): oshibki.append(f"латиница в названии: {kl}")
        tekst = p["nazvanie"] + p["opisanie"]
        if "—" in tekst: oshibki.append(f"длинное тире: {kl}")
        if re.search(r"\bот \d[\d ]*(₽|руб)|https?://|\+7|8 ?\(?9\d\d", tekst): oshibki.append(f"«от», ссылка или телефон: {kl}")
        if re.search(r"\bлеч|избав|похуде|-\d+ ?кг|целлюлит уйд", tekst, re.I): oshibki.append(f"медицинское обещание?: {kl}")
        if p["cena"] is not None and p["cena"] <= 1: oshibki.append(f"цена 0 или 1: {kl}")
    return oshibki


def main():
    poz = fitnes_pozicii()
    poz += spa_pozicii(IMPERIAL, "imp", "sayt: balance-fit.ru/spa/price")
    poz += spa_pozicii(ABRICOSOVO, "abr", "sayt: balance-fit.ru/spa/price_abricosovo")
    osh = proverit(poz)
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = Workbook(); wb.remove(wb.active)
    zalivka = {"готово": "C6EFCE", "подтвердить": "FFEB9C"}
    for kod, imya in KLUBY.items():
        ws = wb.create_sheet(imya)
        ws.append(["Раздел", "Название позиции", "Описание", "Цена, ₽", "Единица", "Статус", "Что нужно от клуба", "Откуда цена"])
        for c in ws[1]: c.font = Font(bold=True)
        for p in [x for x in poz if x["klub"] == kod]:
            ws.append([p["razdel"], p["nazvanie"], p["opisanie"], p["cena"], p["edinica"], p["status"], p["chto"], p["istochnik"]])
            f = zalivka.get(p["status"], "F8CBAD")
            for c in ws[ws.max_row]: c.fill = PatternFill("solid", fgColor=f)
        for col, w in zip("ABCDEFGH", (24, 60, 60, 10, 12, 30, 52, 34)):
            ws.column_dimensions[col].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "A2"
    wb.save(TUT / "prays-balance-chernovik.xlsx")
    (TUT / "prays-balance.json").write_text(json.dumps(poz, ensure_ascii=False, indent=1))
    svod = {}
    for p in poz:
        s = svod.setdefault(KLUBY[p["klub"]], {})
        k = p["status"].split("?")[0] + "?" if "?" in p["status"] else p["status"]
        s[k] = s.get(k, 0) + 1
    for k, v in svod.items(): print(k, sum(v.values()), v)
    print("ошибок проверки:", len(osh)); [print(" ", o) for o in osh]
    return 1 if osh else 0


if __name__ == "__main__":
    sys.exit(main())
