"""Витрина прайса Balance для согласования с заказчиком (11.12.2026) + выгрузка всех карточек.
python3 vitrina.py <папка страницы> <папка выгрузки>
Страница: как позиции будут выглядеть на Яндекс Картах – картинка, название, цена, описание; без нашей кухни.
Выгрузка: <клуб>/<NNN> <название>.jpg (1000×1000) + таблица заказчику (tablica_klientu.py), она же – кнопкой на витрине.
Картинка: kartinki/spisok.tsv; нет – серая карточка из kartinki/zaglushki (после догенерации запустить ещё раз)."""
import html, json, re, shutil, sys
from pathlib import Path
from PIL import Image

TUT = Path(__file__).parent
KLUBY = {"imp": ("Империал", "imperial", "Краснодар, ул. Бородинская, 137к2"),
         "abr": ("Абрикосово", "abricosovo", "Краснодар, ул. Бочарникова, 4Б"),
         "adm": ("Адмирал", "admiral", "Туапсе, ул. Портовиков, 39/5")}


def kartinki():
    k = {}
    for r in (TUT / "kartinki/zaglushki/spisok.tsv").read_text().splitlines():
        if r: i, kl, naz = r.split("\t"); k[(kl, naz)] = (TUT / "kartinki/zaglushki" / f"{i}.jpg", True)
    for r in (TUT / "kartinki/spisok.tsv").read_text().splitlines():
        if r: i, kl, naz, _ = r.split("\t"); k[(kl, naz)] = (TUT / "kartinki" / KLUBY[kl][1] / f"{i}.jpg", False)
    return k


def cena(x):
    if not x["cena"]: return '<span class="net">Пришлите нам цену</span>'
    return f'{x["cena"]:,}'.replace(",", " ") + " ₽" + (f' <span class="ed">· {html.escape(x["edinica"])}</span>' if x["edinica"] else "")


def imya_fajla(s):
    return re.sub(r'[\\/:*?"<>|«»]', "", s).strip()[:120]


def main(stranica, vygruzka):
    stranica, vygruzka = Path(stranica), Path(vygruzka)
    pr = json.loads((TUT / "prays-karty-balance.json").read_text()); k = kartinki()
    shutil.rmtree(stranica / "img", ignore_errors=True); (stranica / "img").mkdir(parents=True)
    shutil.copy(Path.home() / "Sites/balance-fit/public/_t/static/tild3539-3835-4330-a130-613337626539/favicon.ico", stranica / "favicon.ico")  # значок как у balance-fit.ru; старые webp от прошлого состава не оставляем (строка выше)
    nav, telo, seryh = [], [], 0
    bez = {kod: sum(1 for x in pr if x["klub"] == kod and not x["cena"]) for kod in KLUBY}
    for kod, (imya, papka, adr) in KLUBY.items():
        poz = [x for x in pr if x["klub"] == kod]
        dv = vygruzka / imya; dv.mkdir(parents=True, exist_ok=True)
        nav.append(f'<a href="#{papka}">{imya} <span>{len(poz)}</span>' + (f' <em>{bez[kod]} без цены</em>' if bez[kod] else '') + '</a>')
        telo.append(f'<section id="{papka}"><h2>Balance {imya}</h2><p class="adr">{adr} · {len(poz)} позиций' + (f' · <b class="krasn">нужны цены: {bez[kod]}</b>' if bez[kod] else '') + '</p>')
        kat = None
        for n, x in enumerate(poz, 1):
            src, seraya = k[(kod, x["nazvanie"])]; seryh += seraya
            shutil.copy(src, dv / f"{n:03d} {imya_fajla(x['nazvanie'])}.jpg")
            w = stranica / "img" / f"{kod}-{n:03d}.webp"
            im = Image.open(src).convert("RGB"); im.thumbnail((640, 640)); im.save(w, "WEBP", quality=80)
            if x["kategoriya"] != kat:
                if kat: telo.append("</div>")
                kat = x["kategoriya"]; telo.append(f'<h3>{html.escape(kat)}</h3><div class="grid">')
            dop = html.escape(x["opisanie"][len(x["kratkoe"]):].strip()).replace("\n\n", "</p><p>")
            telo.append(f'''<article{' class="bezceny"' if not x["cena"] else ''}><img src="img/{kod}-{n:03d}.webp" alt="{html.escape(x['nazvanie'])}" loading="lazy">
<div class="t">{'<span class="pop">Популярное</span>' if x.get('populyarnyy') else ''}<h4>{html.escape(x['nazvanie'])}</h4>
<div class="c">{cena(x)}</div><p>{html.escape(x['kratkoe'])}</p>{f'<details><summary>Полное описание</summary><p>{dop}</p></details>' if dop else ''}</div></article>''')
        telo.append("</div></section>")
    from tablica_klientu import sobrat as tablica  # таблица заказчику: без нашей кухни, с колонками для правок
    tablica(stranica / "balance-uslugi-i-ceny.xlsx"); shutil.copy(stranica / "balance-uslugi-i-ceny.xlsx", vygruzka / "Balance – услуги и цены для Яндекс Карт.xlsx")
    (vygruzka / "Прайс Balance – тексты для Яндекс Карт.xlsx").unlink(missing_ok=True)  # внутренняя таблица заказчику не уходит
    (stranica / "index.html").write_text(SHABLON.replace("%NAV%", "".join(nav)).replace("%TELO%", "\n".join(telo)).replace("%NUZHNO%", NUZHNO if sum(bez.values()) else "")
                                         .replace("%SERYE%", " Серая картинка – фото появится позже." if seryh else "").replace("%VSEGO%", str(len(pr))).replace("%BEZ%", str(sum(bez.values())))
                                         .replace("%BEZKL%", ", ".join(f"{KLUBY[k][0]} – {v}" for k, v in bez.items() if v)))
    print(f"позиций: {len(pr)}, серых карточек: {seryh}, выгрузка: {vygruzka}")


NUZHNO = '''<div class="nuzhno"><p><b>Нужны цены на %BEZ% позиций.</b> Без цены Яндекс не показывает позицию в карточке клуба.</p><p>Такие позиции обведены красным и подписаны «Пришлите нам цену». Пришлите, пожалуйста, цены по ним: %BEZKL%.</p></div>'''  # только пока есть позиции без цены

SHABLON = """<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><link rel="icon" href="favicon.ico"><title>Balance – прайс для Яндекс Карт</title>
<style>
:root{--kr:#ff3f4a;--bg:#0b0b0b;--card:#171717;--tx:#f2f2f2;--mut:#9a9a9a;--ln:#2a2a2a;--ac:#c3e900}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.55 -apple-system,system-ui,"Segoe UI",sans-serif}
header{max-width:1180px;margin:0 auto;padding:32px 16px 8px}header .logo{font-size:28px;font-weight:600}header .logo b{color:var(--ac)}
h1{font-size:30px;line-height:1.2;margin:14px 0 8px}.lead{color:var(--mut);max-width:760px;margin:0}
nav{position:sticky;top:0;z-index:5;background:rgba(11,11,11,.92);backdrop-filter:blur(8px);border-bottom:1px solid var(--ln)}
nav div{max-width:1180px;margin:0 auto;padding:10px 16px;display:flex;gap:8px;overflow-x:auto}
nav a{color:var(--tx);text-decoration:none;padding:7px 14px;border:1px solid var(--ln);border-radius:999px;white-space:nowrap}nav a span{color:var(--mut)}
main{max-width:1180px;margin:0 auto;padding:8px 16px 80px}section{padding-top:20px;scroll-margin-top:56px}
h2{font-size:26px;margin:24px 0 2px}.adr{color:var(--mut);margin:0 0 6px}h3{font-size:19px;margin:30px 0 12px;color:var(--ac)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px}
article{background:var(--card);border:1px solid var(--ln);border-radius:14px;overflow:hidden;display:flex;flex-direction:column}
article img{display:block;width:100%;aspect-ratio:1/1;object-fit:cover;cursor:zoom-in}
.t{padding:12px 14px 14px}h4{font-size:16px;line-height:1.3;margin:4px 0 6px}.c{font-weight:700;font-size:17px;margin-bottom:6px}
.ed{font-weight:400;color:var(--mut);font-size:14px}.net{display:inline-block;background:var(--kr);color:#fff;font-size:15px;font-weight:700;padding:4px 12px;border-radius:8px}
article.bezceny{border:2px solid var(--kr)}.krasn{color:var(--kr)}nav a em{font-style:normal;color:#fff;background:var(--kr);font-size:12.5px;font-weight:600;padding:1px 7px;border-radius:999px;margin-left:4px}
.nuzhno{max-width:760px;margin:16px 0 4px;padding:14px 16px;border:2px solid var(--kr);border-radius:14px;background:rgba(255,63,74,.1)}.nuzhno b{color:var(--kr)}.nuzhno p{margin:4px 0}
.t p{margin:6px 0;font-size:14.5px;color:#cfcfcf}.pop{display:inline-block;background:var(--ac);color:#000;font-size:12px;font-weight:600;padding:2px 8px;border-radius:999px}
.tab{max-width:760px;margin:12px 0 4px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}.tab p{margin:0;color:var(--mut);flex:1 1 320px;font-size:15px}
.knopka{display:inline-block;background:var(--ac);color:#000;font-weight:700;text-decoration:none;padding:12px 22px;border-radius:12px;white-space:nowrap}
details{margin-top:6px;font-size:14.5px}summary{cursor:pointer;color:var(--ac)}details p{color:#cfcfcf}
#lb{position:fixed;inset:0;background:rgba(0,0,0,.9);display:none;align-items:center;justify-content:center;z-index:99;padding:16px}
#lb img{max-width:100%;max-height:92vh;border-radius:12px}#lb button{position:absolute;top:12px;right:16px;font-size:34px;background:none;border:0;color:#fff;cursor:pointer}
@media(max-width:640px){h1{font-size:24px}.grid{grid-template-columns:1fr}}
</style></head><body>
<header><div class="logo">Balance<b>✦</b></div><h1>Товары и услуги для карточек клубов на Яндекс Картах</h1>
<p class="lead">%VSEGO% позиций по трём клубам. Так они будут выглядеть в карточках клубов: картинка, название, цена и описание. Пожалуйста, проверьте названия, цены и описания.%SERYE%</p>
%NUZHNO%
<div class="tab"><a class="knopka" href="storis/" style="margin-right:10px">Истории в Яндекс Картах →</a><a class="knopka" href="balance-uslugi-i-ceny.xlsx" download="Balance – услуги и цены для Яндекс Карт.xlsx">Скачать таблицу Excel</a>
<p>Правки удобнее вносить в таблицу: по листу на клуб, впишите цены, поправьте названия и описания, уберите лишнее, а новые услуги добавьте на отдельный лист. Готовую таблицу пришлите нам.</p></div></header>
<nav><div>%NAV%</div></nav><main>%TELO%</main>
<div id="lb" onclick="this.style.display='none'"><button aria-label="Закрыть">×</button><img alt=""></div>
<script>document.querySelectorAll("article img").forEach(i=>i.onclick=()=>{const l=document.getElementById("lb");l.querySelector("img").src=i.src;l.style.display="flex"})</script>
</body></html>"""

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
