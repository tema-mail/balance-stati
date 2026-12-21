#!/usr/bin/env python3
"""Сторис ЯК Баланса v2 (Артём 21.12.2026): живые кадры с людьми, плашка по направлению, без звезды.
  python3 sobrat_storis.py nabor <клуб>   – v2/<клуб>/nabor.json + img/ (кадр: gen/ → готовый кадр прайса → настоящий)
  python3 sobrat_storis.py spisok          – что чем заполнено, по всем клубам
Рендер – render.mjs (флаг bez_zvezdy), вход v2/<клуб>/, выход v2/<клуб>/out/<история>/NN.jpg."""
import json, re, shutil, sys
from pathlib import Path
from PIL import Image, ImageOps

TUT = Path(__file__).resolve().parent
GEN2 = TUT.parent / "prays/kartinki/gen2"
sys.path.insert(0, str(TUT.parent / "prays"))
from kartinki_podpisi import CVETA
from gen_prays_gpt import FB

KL = {"imperial": "imp", "abricosovo": "abr", "admiral": "adm"}
# цвет плашки истории – по направлению (Артём 19.12): фитнес красный, вода синий, дети зелёный, спа тёмно-синий
CVET = {"kak-projti": "spa", "bassejn": "basseyn", "zal": "fitnes", "gruppovye": "fitnes", "sajkl": "fitnes", "karty": "fitnes",
        "svo": "fitnes", "deti": "deti", "spa": "spa", "massazh": "spa", "kafe": "olivkovyy"}
# готовые живые кадры прайса этого же клуба (Артём 19.12: «где подходит – бери, новое не рисуй»)
IMPA = "FB:05_Империал/Бассейн/Групповые/"
GOTOVO = {
    "imp": {"gruppovye-2": "imp-yoga", "gruppovye-4": "imp-boks", "gruppovye-5": "imp-step", "deti-4": "imp-shkola",
            "karty-2": "imp-bezlimit", "karty-3": "imp-dnevnaya", "svo-2": "imp-korporativ"},
    "abr": {"zal-4": "abr-funkc", "gruppovye-2": "abr-reformer", "gruppovye-4": IMPA + "ALX03749.jpg", "gruppovye-5": "abr-step",
            "deti-2": "abr-detklub", "deti-4": "abr-shkola", "karty-2": "abr-3mes", "karty-3": "abr-dnevnaya", "svo-2": "abr-korporativ"},
    "adm": {"zal-3": "adm-dnevnaya", "zal-4": "adm-krossfit", "zal-5": "adm-lfk", "gruppovye-3": "adm-yoga", "gruppovye-4": "adm-akva",
            "gruppovye-5": "adm-silovaya", "deti-2": "adm-tancy", "deti-4": "adm-lager", "karty-2": "adm-bezlimit",
            "karty-3": "adm-3mes", "svo-2": "adm-korporativ"},
}

# Артём 21.12 (2): в «Как пройти» и массаже не ставить пустой цвет – здание, парковка, кабинет живым фото.
# yak-foto/ – фото из карточек клубов на Яндекс Картах (разделы «Снаружи»), FB: – фотобанк клиента.
YF = "YF:"
DOP = {
    "imp": {"kak-projti-1": YF + "imp-fasad-1-bez.jpg", "kak-projti-2": YF + "imp-fasad-2-bez.jpg",
            # Артём 21.12 (3): в бассейне не тренируются, массаж – только в кабинете
            "svo-1": "FB:05_Империал/Тренажерка/Тренажерный  зал/DSC08518.JPG",
            "spa-2": "FB:05_Империал/SPA/Массаж/ALX05025.jpg"},
    "adm": {"kak-projti-1": YF + "adm-3.jpg", "kak-projti-2": YF + "adm-5.jpg",
            "svo-1": "FB:06_Адмирал/Фото с открытия мини/photo-0311.jpg",
            "svo-3": "FB:06_Адмирал/Фото с открытия мини/photo-0319.jpg",
            "zal-2": "FB:06_Адмирал/Фото с открытия мини/photo-0308.jpg"},
    "abr": {"massazh-1": "FB:02_СПА/Balance/_HOY5326.jpg", "massazh-2": "FB:02_СПА/Balance/_HOY5362.jpg",
            "massazh-3": "FB:02_СПА/Balance/_HOY5334.jpg",
            "svo-1": "FB:07_Абрикосово/Фотосессия 26.07.26 Balance_Абрикосово/Web/_HOY6716.jpg",
            "gruppovye-2": "FB:07_Абрикосово/Фотосессия 26.07.26 Balance_Абрикосово/Web/_HOY7147.jpg"},
}
# Артём 21.12 (2): у каждого слайда – подпись-выгода. Факты – из прайса клиента (prays-karty-balance.json):
# сауны, йога, пилатес в группе, кроссфит входят в карту; реформер и массаж – отдельно.
FOKUS = {"adm": {"kak-projti-2": "center 90%", "zal-2": "69% center", "svo-3": "42% center"},
         "imp": {"kak-projti-2": "center 95%", "svo-1": "41% center"},
         "abr": {"svo-1": "34% center", "gruppovye-2": "42% center"}}  # парковка – разметка внизу кадра
KARTA = "Входит в клубную карту"
TEKST = {
    "imp": {"kak-projti-2": "Удобно приехать на машине", "kak-projti-3": "Проход по клубной карте",
            "bassejn-3": "Входят в клубную карту", "bassejn-4": "Входят в клубную карту",
            "zal-1": "Профессиональные тренажёры для любого уровня",
            "gruppovye-2": "Йога и пилатес в группе входят в клубную карту", "gruppovye-3": "Тренировка на велотренажёрах в группе",
            "gruppovye-4": "Бокс для взрослых с нуля и детские секции",
            "spa-2": "Спортивный, расслабляющий, лимфодренажный", "spa-3": "Фитобочка, скраб, обёртывание и массаж",
            "spa-4": "Водные процедуры в Balance спа", "kafe-3": "Блюда и торты к вашему празднику"},
    "abr": {"bassejn-4": KARTA, "zal-1": "Профессиональные тренажёры для любого уровня",
            "zal-3": "Беговые дорожки и кардиотренажёры", "zal-4": "Кроссфит в группе входит в клубную карту",
            "gruppovye-2": "Реформер – в малой группе или один на один", "gruppovye-3": "Бокс для взрослых с нуля и детские секции",
            "gruppovye-5": "Выберите занятие и время на сайте",
            "massazh-2": "Восстановление после тренировок", "massazh-3": "Сеанс 60 минут – снимает стресс и отёки",
            "kafe-2": "Легко держать свой план питания", "kafe-3": "Перекус до и после тренировки"},
    "adm": {"kak-projti-2": "Удобно приехать на машине", "kak-projti-3": "Ресепшен сразу за входом",
            "bassejn-2": "Входят в клубную карту", "bassejn-3": KARTA, "bassejn-4": KARTA,
            "zal-1": "Профессиональные тренажёры для любого уровня", "zal-3": "Беговые дорожки и кардиотренажёры",
            "zal-4": "Кроссфит в группе входит в клубную карту", "sajkl-3": "Выберите занятие и время на сайте",
            "gruppovye-2": "Пилатес на специальном тренажёре", "gruppovye-3": "Йога и пилатес в группе входят в клубную карту"},
}


def meta(klub):
    """Название кружка, кнопка и ссылка – из vylozhit.md первой отрисовки."""
    m = {}
    for r in (TUT / klub / "vylozhit.md").read_text().splitlines():
        x = re.match(r"\d+\. \*\*(.+?)\*\* \(\d+ сл\.\) – кнопка «(.+?)» → (\S+)", r)
        if x: m[re.search(r"utm_campaign=\w+-([\w-]+)", x.group(3)).group(1)] = {"nazvanie": x.group(1), "knopka": x.group(2), "ssylka": x.group(3)}
    return m


def istochnik(klub, sid, n, sl):
    k = KL[klub]; key = f"{sid}-{n}"
    g = TUT / "gen" / f"{k}-{key}.png"
    if g.exists(): return g, "новый кадр"
    v = DOP[k].get(key)
    if v: return (TUT / "yak-foto" / v[3:] if v.startswith(YF) else FB / v[3:]), "живое фото"
    v = GOTOVO[k].get(key)
    if v: return (FB / v[3:] if v.startswith("FB:") else GEN2 / f"{v}.png"), f"кадр прайса {Path(v).stem}"
    if sl.get("foto"): return TUT / klub / sl["foto"], "настоящий"
    return None, "цвет"


def nabor(klub):
    n = json.loads((TUT / klub / "nabor.json").read_text())
    d = TUT / "v2" / klub; (d / "img").mkdir(parents=True, exist_ok=True)
    if not (d / "brend").exists(): shutil.copytree(TUT / klub / "brend", d / "brend")
    n["brend"]["cvet"].update(CVETA); n["bez_zvezdy"] = True
    mt = meta(klub); stroki = []
    zh = d / "img" / "istochniki.json"  # из какого файла сделан каждый кадр: сменили источник – пересобрать
    byl = json.loads(zh.read_text()) if zh.exists() else {}; stal = {}
    for s in n["storis"]:
        s["cvet"] = CVET[s["id"]]; s.update(mt.get(s["id"], {}))
        for i, sl in enumerate(s["slajdy"], 1):
            src, chto = istochnik(klub, s["id"], i, sl)
            if src:
                out = d / "img" / f"{s['id']}-{i}.jpg"
                stal[out.name] = str(src)
                if not out.exists() or out.stat().st_mtime < src.stat().st_mtime or byl.get(out.name) != str(src):
                    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB"); im.thumbnail((1700, 1700)); im.save(out, quality=90)
                sl["foto"] = f"img/{s['id']}-{i}.jpg"
                if sl.get("shablon") == "cvet": sl["shablon"] = "foto-plashka"
                f = FOKUS.get(KL[klub], {}).get(f"{s['id']}-{i}")
                if f: sl["fokus"] = f
                sl["fokus"] = "center 40%" if chto not in ("настоящий", "живое фото") else sl.get("fokus", "center")
            t = TEKST[KL[klub]].get(f"{s['id']}-{i}")
            if t and not sl.get("tekst"): sl["tekst"] = t
            stroki.append(f"{s['id']}-{i}\t{chto}\t{sl.get('zagolovok','')}")
    (d / "nabor.json").write_text(json.dumps(n, ensure_ascii=False, indent=1))
    zh.write_text(json.dumps(stal, ensure_ascii=False, indent=1))
    return stroki


if __name__ == "__main__":
    kom = sys.argv[1]
    if kom == "nabor":
        for r in nabor(sys.argv[2]): pass
        print("набор:", sys.argv[2])
    elif kom == "spisok":
        from collections import Counter
        for kl in KL:
            st = nabor(kl); c = Counter(r.split("\t")[1].split(" ")[0] for r in st)
            print(kl, len(st), dict(c))
