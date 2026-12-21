#!/usr/bin/env python3
"""Страница «как в Яндекс Картах» для заказчика: 3 карточки клубов, кружки историй, просмотр по нажатию.
  python3 stranica_storis.py <папка-выхода>   (например ~/Sites/klientam/balance-prays/storis)
Берёт отрисованные слайды v2/<клуб>/out/<история>/NN.jpg и порядок/названия/кнопки из v2/<клуб>/nabor.json.
Карточка клуба – данные с Яндекс Карт (аудит 19.11.2026). Логотипов Яндекса нет: это макет, а не сервис."""
import html, json, shutil, sys
from pathlib import Path
from PIL import Image

TUT = Path(__file__).resolve().parent
KLUBY = [
    {"kod": "imperial", "nazv": "Balance Империал", "gorod": "Краснодар", "adres": "Краснодар, Бородинская ул., 137, корп. 2",
     "ocenok": "1 728 оценок", "fon": "bassejn-1"},
    {"kod": "abricosovo", "nazv": "Balance Абрикосово", "gorod": "Краснодар", "adres": "Краснодар, ул. имени Героя Георгия Бочарникова, 4, стр. Б",
     "ocenok": "962 оценки", "fon": "bassejn-1"},
    {"kod": "admiral", "nazv": "Balance Адмирал", "gorod": "Туапсе", "adres": "Туапсе, ул. Портовиков, 39/5",
     "ocenok": "203 оценки", "fon": "bassejn-1"},
]


def webp(src, dst, w):
    im = Image.open(src).convert("RGB")
    if im.width > w: im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im.save(dst, "WEBP", quality=80, method=6)


PRAYS = TUT.parent / "prays" / "prays-karty-balance.json"  # тот же прайс, что на витрине ../
KOD3 = {"imperial": "imp", "abricosovo": "abr", "admiral": "adm"}


def tovary(kod):
    """Позиции прайса клуба для вкладки «Товары и услуги» (Артём 21.12: «загрузи в раздел товары, всё по клубам»).
    Картинка – ../img/<клуб>-NNN.webp витрины: та же нумерация, что в vitrina.py."""
    k3 = KOD3[kod]; pr = [x for x in json.loads(PRAYS.read_text()) if x["klub"] == k3]
    return [{"kat": x["kategoriya"], "nazv": x["nazvanie"], "cena": x["cena"], "ed": x["edinica"] or "",
             "kr": x["kratkoe"], "op": x["opisanie"], "pop": bool(x.get("populyarnyy")), "img": f"../img/{k3}-{n:03d}.webp"}
            for n, x in enumerate(pr, 1)]


FAV = Path.home() / "Sites/balance-fit/public/_t/static/tild3539-3835-4330-a130-613337626539/favicon.ico"


TOVARY = "--tovary" in sys.argv  # вкладка «Товары и услуги» в макете; у Баланса не включаем (Артём 21.12: «у Баланса ничего не менять»)


def sobrat(out):
    out = Path(out).expanduser(); img = out / "img"
    if img.exists(): shutil.rmtree(img)
    img.mkdir(parents=True)
    shutil.copy(FAV, out / "favicon.ico")  # значок как у сайта balance-fit.ru (Артём 21.12)
    dannye = []
    for k in KLUBY:
        d = TUT / "v2" / k["kod"]; n = json.loads((d / "nabor.json").read_text())
        ist = []
        for s in n["storis"]:
            sl = sorted((d / "out" / s["id"]).glob("*.jpg"))
            if not sl: continue
            fn = []
            for f in sl:
                nm = f"{k['kod']}-{s['id']}-{f.stem}.webp"; webp(f, img / nm, 720); fn.append(f"img/{nm}")
            kr = f"{k['kod']}-{s['id']}-krug.webp"
            iz = next((i for i, x in enumerate(s["slajdy"]) if x.get("foto")), 0)  # кружок – первый слайд с фото
            Image.open(sl[min(iz, len(sl) - 1)]).convert("RGB").crop((0, 260, 1080, 1340)).resize((180, 180), Image.LANCZOS).save(img / kr, "WEBP", quality=82)
            ist.append({"id": s["id"], "nazv": s.get("nazvanie", s["id"]), "knopka": s.get("knopka", "Подробнее"),
                        "ssylka": s.get("ssylka", ""), "krug": f"img/{kr}", "slajdy": fn})
        fon = d / "img" / f"{k['fon']}.jpg"
        fk = f"{k['kod']}-fon.webp"; im = Image.open(fon).convert("RGB")
        w, h = im.size; nh = int(w * 0.62); y = max(0, (h - nh) // 3); im.crop((0, y, w, y + nh)).resize((720, 446), Image.LANCZOS).save(img / fk, "WEBP", quality=80)
        dannye.append({**k, "fon": f"img/{fk}", "istorii": ist, "tovary": tovary(k["kod"]) if TOVARY else []})
    (out / "index.html").write_text(SHABLON.replace("%DANNYE%", json.dumps(dannye, ensure_ascii=False)))
    print("клубов:", len(dannye), "историй:", sum(len(k["istorii"]) for k in dannye),
          "слайдов:", sum(len(i["slajdy"]) for k in dannye for i in k["istorii"]),
          "позиций:", sum(len(k["tovary"]) for k in dannye), "→", out)


SHABLON = r"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow">
<link rel="icon" href="favicon.ico"><title>Balance – истории в Яндекс Картах</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font:15px/1.35 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;background:#e9ecef;color:#111;min-height:100vh}
.vverh{max-width:980px;margin:0 auto;padding:24px 16px 8px;display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between}
.vverh h1{font-size:22px}
.vverh p{color:#555;font-size:14px;max-width:560px;margin-top:4px}
.vverh a{color:#005653;font-weight:600;text-decoration:none}
.vkl{display:flex;gap:8px;justify-content:center;padding:8px 16px 16px;flex-wrap:wrap}
.vkl button{border:0;border-radius:20px;padding:9px 16px;font:600 14px inherit;background:#fff;color:#111;cursor:pointer;box-shadow:0 1px 2px #0002}
.vkl button.on{background:#111;color:#fff}
.tel{width:390px;max-width:100%;margin:0 auto 40px;background:#fff;border-radius:28px;overflow:hidden;box-shadow:0 10px 40px #0003;position:relative}
.fon{height:242px;background:#ccc center/cover}
.karta{padding:16px 16px 8px;border-radius:20px 20px 0 0;margin-top:-20px;background:#fff;position:relative}
.karta h2{font-size:24px;line-height:1.15}
.kat{color:#666;font-size:14px;margin:2px 0 10px}
.reyt{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:14px}
.ball{font-weight:700;font-size:18px}
.zv{color:#fc3f1d;letter-spacing:1px}
.nagr{display:inline-block;background:#fff4d6;color:#7a5600;border-radius:8px;padding:3px 8px;font-size:12px;font-weight:600;margin-top:10px}
.otkr{color:#1a7f37;font-size:14px;margin-top:10px}
.adr{color:#333;font-size:14px;margin-top:4px}
.kn{display:flex;gap:8px;margin:14px 0 6px}
.kn span{flex:1;text-align:center;background:#f2f3f5;border-radius:12px;padding:10px 0;font-weight:600;font-size:14px}
.kn span.gl{background:#ffdb4d}
.krugi{display:flex;align-items:flex-start;gap:12px;overflow-x:auto;padding:12px 16px 18px;scrollbar-width:none}
.krugi::-webkit-scrollbar{display:none}
.krug{flex:0 0 76px;display:flex;flex-direction:column;align-items:center;justify-content:flex-start;padding:0;text-align:center;cursor:pointer;background:none;border:0;font:inherit}
.krug i{display:block;width:72px;height:72px;margin:0 auto;border-radius:50%;padding:3px;background:linear-gradient(135deg,#ff3f49,#ffb400)}
.krug img{width:100%;height:100%;border-radius:50%;border:2px solid #fff;object-fit:cover;display:block}
.krug.vid i{background:#d0d3d8}
.krug b{display:block;font-weight:500;font-size:12px;line-height:1.2;margin-top:6px;color:#222}
.vkladki{display:flex;gap:18px;padding:4px 16px 0;border-bottom:1px solid #eee;font-size:14px;color:#666;overflow-x:auto}
.vkladki span{padding:10px 0;white-space:nowrap}
.vkladki span.on{color:#111;font-weight:600;border-bottom:2px solid #111}
.vkladki button{padding:10px 0;white-space:nowrap;background:none;border:0;border-bottom:2px solid transparent;font:inherit;color:#666;cursor:pointer}
.vkladki button.on{color:#111;font-weight:600;border-bottom-color:#111}
.kats{display:flex;gap:8px;overflow-x:auto;padding:12px 16px 4px;scrollbar-width:none}.kats::-webkit-scrollbar{display:none}
.kats a{flex:0 0 auto;background:#f2f3f5;border-radius:16px;padding:7px 12px;font-size:13px;color:#111;text-decoration:none;white-space:nowrap}
.tv h3{font-size:18px;padding:16px 16px 8px;scroll-margin-top:8px}
.tv h3 small{color:#888;font-weight:400;font-size:14px;margin-left:4px}
.tg{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:0 16px}
.tg button{display:block;text-align:left;background:#fff;border:0;padding:0;font:inherit;cursor:pointer;color:#111}
.tg img{width:100%;aspect-ratio:1/1;object-fit:cover;border-radius:12px;display:block;background:#eee}
.tg .c{font-weight:700;font-size:15px;margin-top:6px}.tg .c small{font-weight:400;color:#888;font-size:12px}
.tg .n{font-size:13px;line-height:1.25;margin-top:2px;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
#tov{position:fixed;inset:0;background:#0008;z-index:12;display:none;align-items:flex-end;justify-content:center}
#tov.on{display:flex}
#tov .list{background:#fff;width:390px;max-width:100%;max-height:92vh;overflow:auto;border-radius:20px 20px 0 0;padding:0 0 24px;position:relative}
#tov img{width:100%;aspect-ratio:1/1;object-fit:cover;display:block}
#tov .tx{padding:14px 16px}#tov h4{font-size:19px;line-height:1.25}#tov .c{font-weight:700;font-size:20px;margin:6px 0 10px}
#tov p{font-size:14px;color:#333;margin:0 0 8px;white-space:pre-line}
#tov .x{position:absolute;top:10px;right:10px;width:36px;height:36px;border-radius:50%;border:0;background:#fffd;font-size:24px;cursor:pointer}
.prays{display:block;margin:14px 16px 18px;padding:14px;border-radius:14px;background:#f2f3f5;color:#111;text-decoration:none;font-weight:600}
.prays small{display:block;font-weight:400;color:#666;margin-top:2px}
.podpis{color:#777;font-size:12px;text-align:center;padding:0 16px 24px}
/* просмотр */
#pr{position:fixed;inset:0;background:#000;z-index:10;display:none;align-items:center;justify-content:center}
#pr.on{display:flex}
.kadr{position:relative;width:min(100vw,calc(100vh*9/16));width:min(100vw,calc(100dvh*9/16));aspect-ratio:9/16;background:#111;overflow:hidden}
.kadr img.sl{width:100%;height:100%;object-fit:cover;display:block;user-select:none;-webkit-user-drag:none}
.polosy{position:absolute;top:10px;left:10px;right:10px;display:flex;gap:4px;z-index:3}
.polosy span{flex:1;height:3px;border-radius:2px;background:#ffffff55;overflow:hidden}
.polosy span i{display:block;height:100%;width:0;background:#fff}
.shapka{position:absolute;top:22px;left:12px;right:12px;display:flex;align-items:center;gap:10px;color:#fff;z-index:3;font-weight:600;font-size:14px;text-shadow:0 1px 3px #0008}
.shapka img{width:32px;height:32px;border-radius:50%;object-fit:cover;border:1.5px solid #fff}
.shapka .x{margin-left:auto;font-size:28px;line-height:1;cursor:pointer;background:none;border:0;color:#fff;padding:4px 6px}
.lev,.prav{position:absolute;top:70px;bottom:90px;z-index:2;cursor:pointer}
.lev{left:0;width:35%}.prav{right:0;width:65%}
.knopka{position:absolute;left:16px;right:16px;bottom:22px;z-index:3;display:block;text-align:center;background:#fff;color:#111;border-radius:14px;padding:13px 0;font-weight:700;text-decoration:none}
.str{position:fixed;top:50%;transform:translateY(-50%);z-index:11;background:#ffffff22;border:0;color:#fff;font-size:28px;width:48px;height:48px;border-radius:50%;cursor:pointer}
.str.l{left:16px}.str.r{right:16px}
@media (max-width:600px){.str{display:none}.tel{border-radius:0;box-shadow:none}body{background:#fff}.vverh,.vkl{padding-left:12px;padding-right:12px}}
</style></head><body>
<div class="vverh"><div><h1>Истории Balance в Яндекс Картах</h1>
<p>Так карточки клубов будут выглядеть в приложении. Нажмите на кружок – история откроется на весь экран. Касание справа – следующий слайд, слева – предыдущий.</p></div>
<a href="../">← Прайс для карт</a></div>
<div class="vkl" id="vkl"></div>
<div class="tel" id="tel"></div>
<div id="tov" onclick="if(event.target.id=='tov')tovz()"></div>
<div id="pr"><button class="str l" id="sl">‹</button><div class="kadr" id="kadr"></div><button class="str r" id="sr">›</button></div>
<script>
const D=%DANNYE%;const vid=new Set();let K=0;
const $=s=>document.querySelector(s);
function vkl(){$('#vkl').innerHTML=D.map((k,i)=>`<button class="${i==K?'on':''}" onclick="klub(${i})">${k.nazv.replace('Balance ','')}</button>`).join('')}
let V='o';
function vk(v){V=v;klub(K);if(v=='t')document.querySelector('.vkladki').scrollIntoView({block:'start'})}
function klub(i){if(i!==K)V='o';K=i;vkl();const k=D[i];
 $('#tel').innerHTML=`<div class="fon" style="background-image:url(${k.fon})"></div><div class="karta"><h2>${k.nazv}</h2>
 <div class="kat">Фитнес-клуб · ${k.gorod}</div>
 <div class="reyt"><span class="ball">5,0</span><span class="zv">★★★★★</span><span style="color:#666">${k.ocenok}</span></div>
 <div class="nagr">Хорошее место 2026</div><div class="otkr">Открыто до 23:00</div><div class="adr">${k.adres}</div>
 <div class="kn"><span class="gl">Маршрут</span><span>Позвонить</span><span>Сайт</span></div></div>
 <div class="krugi">${k.istorii.map((s,j)=>`<button class="krug ${vid.has(k.kod+s.id)?'vid':''}" onclick="otkr(${j},0)"><i><img src="${s.krug}" alt=""></i><b>${s.nazv}</b></button>`).join('')}</div>
 <div class="vkladki"><button class="${V=='o'?'on':''}" onclick="vk('o')">Обзор</button>${k.tovary.length?`<button class="${V=='t'?'on':''}" onclick="vk('t')">Товары и услуги</button>`:'<span>Товары и услуги</span>'}<span>Фото</span><span>Отзывы</span><span>Новости</span></div>
 ${!k.tovary.length?`<a class="prays" href="../">Товары и услуги – прайс клуба<small>Цены и картинки позиций для карточки</small></a>`:V=='t'?tovary(k):`<a class="prays" href="#" onclick="vk('t');return false">Товары и услуги<small>${k.tovary.length} позиций с ценами и фото – нажмите, чтобы посмотреть</small></a>`}
 <div class="podpis">Макет для согласования. Рейтинг и число оценок – с карточки клуба на 19.11.2026.${V=='t'?' Все позиции одним списком – <a href="../">прайс для карт</a>.':''}</div>`;
 if(V=='o')window.scrollTo({top:0})}
const esc=t=>String(t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const rub=x=>x.cena.toLocaleString('ru-RU').replace(/\u00a0/g,' ')+' ₽'+(x.ed?` <small>${esc(x.ed)}</small>`:'');
function tovary(k){const g=[];const pop=k.tovary.filter(x=>x.pop);if(pop.length)g.push(['Популярное',pop]);
 for(const x of k.tovary){let q=g.find(a=>a[0]==x.kat&&a[0]!='Популярное');if(!q){q=[x.kat,[]];g.push(q)}q[1].push(x)}
 return `<div class="kats">${g.map((a,i)=>`<a href="#kt${i}" onclick="document.getElementById('kt${i}').scrollIntoView({behavior:'smooth'});return false">${esc(a[0])}</a>`).join('')}</div>
 <div class="tv">${g.map((a,i)=>`<h3 id="kt${i}">${esc(a[0])}<small>${a[1].length}</small></h3><div class="tg">${a[1].map(x=>`<button onclick="tov(${k.tovary.indexOf(x)})"><img src="${x.img}" alt="" loading="lazy"><div class="c">${rub(x)}</div><div class="n">${esc(x.nazv)}</div></button>`).join('')}</div>`).join('')}</div>`}
function tov(j){const x=D[K].tovary[j];$('#tov').innerHTML=`<div class="list"><button class="x" onclick="tovz()">×</button><img src="${x.img}" alt=""><div class="tx"><h4>${esc(x.nazv)}</h4><div class="c">${rub(x)}</div><p>${esc(x.op||x.kr)}</p></div></div>`;$('#tov').classList.add('on');document.body.style.overflow='hidden'}
function tovz(){$('#tov').classList.remove('on');document.body.style.overflow=''}
let S=0,N=0,T=null,t0=0,dl=5000,pauza=false,ost=0;
function otkr(j,n){S=j;N=n;$('#pr').classList.add('on');document.body.style.overflow='hidden';pokaz()}
function zakr(){clearTimeout(T);cancelAnimationFrame(A);$('#pr').classList.remove('on');document.body.style.overflow='';klub(K)}
let A=0;
function pokaz(){const k=D[K],s=k.istorii[S];vid.add(k.kod+s.id);
 $('#kadr').innerHTML=`<div class="polosy">${s.slajdy.map((_,i)=>`<span><i style="width:${i<N?100:0}%"></i></span>`).join('')}</div>
 <div class="shapka"><img src="${s.krug}" alt=""><span>${s.nazv}</span><button class="x" onclick="zakr()">×</button></div>
 <img class="sl" src="${s.slajdy[N]}" alt="">
 <div class="lev" onclick="nazad()"></div><div class="prav" onclick="vpered()"></div>
 ${N==s.slajdy.length-1&&s.ssylka?`<a class="knopka" href="${s.ssylka}" target="_blank" rel="noopener">${s.knopka}</a>`:''}`;
 const nx=s.slajdy[N+1]||(k.istorii[S+1]||{slajdy:[]}).slajdy[0];if(nx){const p=new Image();p.src=nx}
 clearTimeout(T);cancelAnimationFrame(A);t0=performance.now();ost=dl;
 const bar=$('#kadr .polosy span:nth-child('+(N+1)+') i');
 const tik=()=>{if(!pauza){const p=Math.min(1,(performance.now()-t0)/dl);bar.style.width=p*100+'%'}A=requestAnimationFrame(tik)};tik();
 T=setTimeout(vpered,dl)}
function vpered(){const s=D[K].istorii[S];if(N<s.slajdy.length-1){N++;pokaz()}else if(S<D[K].istorii.length-1){S++;N=0;pokaz()}else zakr()}
function nazad(){if(N>0){N--;pokaz()}else if(S>0){S--;N=D[K].istorii[S].slajdy.length-1;pokaz()}else pokaz()}
$('#sl').onclick=e=>{e.stopPropagation();if(S>0){S--;N=0;pokaz()}};
$('#sr').onclick=e=>{e.stopPropagation();if(S<D[K].istorii.length-1){S++;N=0;pokaz()}else zakr()};
$('#pr').addEventListener('click',e=>{if(e.target.id=='pr')zakr()});
document.addEventListener('keydown',e=>{if(e.key=='Escape'&&$('#tov').classList.contains('on'))tovz();if(!$('#pr').classList.contains('on'))return;if(e.key=='Escape')zakr();if(e.key=='ArrowRight')vpered();if(e.key=='ArrowLeft')nazad()});
let x0=null;$('#kadr').addEventListener('touchstart',e=>{x0=e.touches[0].clientX},{passive:true});
$('#kadr').addEventListener('touchend',e=>{if(x0==null)return;const dx=e.changedTouches[0].clientX-x0;x0=null;
 if(Math.abs(dx)>60){e.preventDefault();if(dx<0&&S<D[K].istorii.length-1){S++;N=0;pokaz()}else if(dx>0&&S>0){S--;N=0;pokaz()}}});
klub(0);
</script></body></html>"""

if __name__ == "__main__":
    sobrat([a for a in sys.argv[1:] if not a.startswith("--")][0])
