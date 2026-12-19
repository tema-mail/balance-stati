"""Правки заказчика (таблица от 16.12.2026, созвон 14.12) → pravki-zakazchika.json; применяет karty.py.
Строки сверяются с отправленной таблицей 14.12 по номеру строки: ключ – (клуб, название, как мы отправляли).
Решения Артёма 19.12: цена «петель» в Абрикосово – 4 700 (как месяц из годовой); остальное – как в таблице заказчика;
йога – «для начинающих» (правится в teksty_karty.py); антицеллюлитный в Абрикосово – 45 минут.
Запуск: python3 pravki_zakazchika.py"""
import json, re
from pathlib import Path
from openpyxl import load_workbook

TUT = Path(__file__).parent
KOD = {"Империал": "imp", "Абрикосово": "abr", "Адмирал": "adm"}
DOP_CENY = {("abr", "Функциональный тренинг с петлями в группе"): 4700}
PEREIMENOVANO = {"Йога в группе для начинающих и продолжающих": "Йога в группе для начинающих"}  # наше название после правки
TEKST_KAK = {("abr", "Антицеллюлитный массаж 60 минут"): "Антицеллюлитный классический массаж 45 минут – 1 сеанс"}


def chislo(v):
    if isinstance(v, (int, float)): return int(v)
    s = re.sub(r"\s", "", str(v or ""))
    return int(s) if s.isdigit() else None


def main():
    nov = load_workbook(TUT / "zakazchik/2026-12-16-tablica-zakazchika.xlsx")
    bylo = load_workbook(TUT / "zakazchik/2026-12-14-otpravleno.xlsx")
    pravki = []
    for imya, kod in KOD.items():
        a, b = nov[imya], bylo[imya]
        for r in range(2, b.max_row + 1):
            naz = b.cell(r, 3).value
            if not naz or b.cell(r, 1).value is None: continue
            naz = PEREIMENOVANO.get(naz, naz)
            k = (kod, naz)
            p = {"klub": kod, "nazvanie": naz,
                 "ubrat": "убра" in str(a.cell(r, 8).value or "").lower(),
                 "cena": DOP_CENY.get(k) or chislo(a.cell(r, 4).value)}
            if k in TEKST_KAK: p["tekst_kak"] = TEKST_KAK[k]
            if a.cell(r, 9).value: p["kommentariy"] = str(a.cell(r, 9).value).strip()
            pravki.append(p)
    (TUT / "pravki-zakazchika.json").write_text(json.dumps(pravki, ensure_ascii=False, indent=1))
    print("строк:", len(pravki), "убрать:", sum(p["ubrat"] for p in pravki),
          "без цены (из оставленных):", [p["nazvanie"] for p in pravki if not p["ubrat"] and not p["cena"]])


if __name__ == "__main__":
    main()
