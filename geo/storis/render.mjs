// Отрисовка сторис и картинок для гео-карточек: nabor.json → JPG.
// Запускается НА claude-vps (там Chrome и playwright-core): обёртка render.sh сама везёт папку туда и обратно.
// node render.mjs <папка-набора>   → <папка>/out/<id-истории>/NN.jpg + out/otchet.json
// Формат nabor.json – README.md рядом.
import { chromium } from '/home/omniadmin/tools/vps-browser/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
import path from 'node:path';

const dir = path.resolve(process.argv[2] || '.');
const N = JSON.parse(fs.readFileSync(path.join(dir, 'nabor.json'), 'utf8'));
const B = N.brend;
const [W, H] = N.razmer || [1080, 1920];
const POLE = N.pole ?? 250; // безопасная зона сверху и снизу
const C = { fon: '#000', akcent: '#c3e900', osnovnoy: '#ff8562', vtoroy: '#2015ff', tekst: '#fff', ...B.cvet };
const esc = (s = '') => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
// типографика: неразрывный пробел перед единицами и после коротких слов, чтобы «+32 °C» и «в зале» не рвались
const nb = (s) => s.replace(/(\d) (?=[°₽%мч]|мин|лет|сек)/g, '$1\u00a0').replace(/(^|[\s«(])([а-яёА-ЯЁ]{1,2}|на|по|от|до|для|без|при) /g, '$1$2\u00a0').replace(/ – /g, '\u00a0– ').replace(/(\d) (?=[а-яёa-z])/gi, '$1\u00a0').replace(/(\d)–(\d)/g, '$1–\u2060$2').replace(/(стр|ул|д|корп|пр|г)\. /g, '$1.\u00a0');
const br = (s = '') => esc(nb(String(s))).replace(/\n/g, '<br>');
const url = (p) => (p ? 'file://' + path.join(dir, p) : '');
const ZVEZDA = (c, s) => `<svg width="${s}" height="${s}" viewBox="0 0 100 100"><path d="M50 0C54 36 64 46 100 50C64 54 54 64 50 100C46 64 36 54 0 50C36 46 46 36 50 0Z" fill="${c}"/></svg>`;
const logo = B.logo ? `<img class="logo" src="${url(B.logo)}">` : '';

const css = `
@font-face{font-family:T;src:url(${url(B.shrift?.tekst)})}
@font-face{font-family:TB;src:url(${url(B.shrift?.zhirnyy || B.shrift?.tekst)})}
@font-face{font-family:A;src:url(${url(B.shrift?.akcent || B.shrift?.zhirnyy)})}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:${W}px;height:${H}px;overflow:hidden;background:${C.fon};color:${C.tekst};font-family:T,Arial,sans-serif}
.s{position:relative;width:${W}px;height:${H}px;overflow:hidden}
.foto{position:absolute;inset:0;background-size:cover;background-position:center}
.logo{position:absolute;left:72px;top:${POLE + 10}px;height:64px}
.metka{position:absolute;right:72px;top:${POLE + 18}px;font:500 34px T;opacity:.85;letter-spacing:.02em}
.z{font-family:TB;font-size:96px;line-height:1.02;letter-spacing:-.01em}
.t{font-size:50px;line-height:1.22;margin-top:28px;opacity:.95}
.ten{position:absolute;left:0;right:0;top:0;height:${POLE + 300}px;background:linear-gradient(rgba(0,0,0,.6),transparent)}
.bigzv{position:absolute;right:-120px;top:${POLE + 200}px;opacity:.9}
.niz{position:absolute;left:72px;right:72px;bottom:${POLE + 20}px}
.grad{position:absolute;left:0;right:0;bottom:0;height:62%;background:linear-gradient(transparent,rgba(0,0,0,.82) 45%,rgba(0,0,0,.92))}
.plashka{position:absolute;left:0;right:0;bottom:0;padding:96px 72px ${POLE + 40}px;border-radius:56px 56px 0 0;display:flex;flex-direction:column;justify-content:flex-start}
.plashka .zv{position:absolute;left:50%;top:-56px;transform:translateX(-50%)}
.cifra{font-family:A;font-size:210px;line-height:.95;letter-spacing:-.01em}
.sp{list-style:none;margin-top:40px}
.sp li{font-size:50px;line-height:1.2;padding:26px 0 26px 76px;position:relative;border-top:2px solid rgba(255,255,255,.18)}
.sp li svg{position:absolute;left:0;top:30px}
.cit{font-size:56px;line-height:1.25}
.avt{font-size:38px;opacity:.8;margin-top:36px}
.adr{position:absolute;left:72px;right:72px;top:${POLE + 96}px;font-size:32px;opacity:.8} /* под логотипом: низ кадра закрывает кнопка Яндекса */
`;

function slajd(s) {
  const cv = C[s.cvet] || s.cvet || C[s._cvet] || C.osnovnoy;
  const foto = s.foto ? `<div class="foto" style="background-image:url('${url(s.foto)}');background-position:${s.fokus || 'center'}"></div>` : '';
  const zag = s.zagolovok ? `<div class="z" data-k>${br(s.zagolovok)}</div>` : '';
  const tek = s.tekst ? `<div class="t" data-k>${br(s.tekst)}</div>` : '';
  const verh = `${logo}${s.metka ? `<div class="metka">${esc(s.metka)}</div>` : ''}`;
  const adr = N.podpis ? `<div class="adr">${esc(N.podpis)}</div>` : '';
  const sh = s.shablon || (s.foto ? 'foto-plashka' : 'cvet');
  if (sh === 'foto') // кадр во весь экран, текст снизу на затемнении
    return `${foto}<div class="grad"></div><div style="position:absolute;left:0;right:0;top:0;height:${POLE+260}px;background:linear-gradient(rgba(0,0,0,.55),transparent)"></div>${verh}<div class="niz">${zag}${tek}</div>${adr}`;
  if (sh === 'foto-plashka') { // кадр сверху, цветная плашка снизу; звёзды – только если в nabor.json нет bez_zvezdy (Баланс 19.12: убрать)
    const vys = s.plashka || 34;
    return `<div class="foto" style="background-image:url('${url(s.foto)}');background-position:${s.fokus || 'center'};bottom:${vys - 3}%"></div><div class="ten"></div>${verh}
      <div class="plashka" style="background:${cv};min-height:${vys}%">${N.bez_zvezdy ? '' : `<div class="zv">${ZVEZDA(C.akcent, 112)}</div>`}${zag}${tek}</div>`;
  }
  if (sh === 'cifra') // крупная цифра: цена, скидка, рейтинг
    return `${foto ? foto + '<div class="grad" style="height:75%"></div>' : ''}<div style="position:absolute;inset:0;${foto ? '' : 'background:' + cv}"></div>${verh}
      <div class="niz">${s.nad ? `<div class="t" style="margin:0 0 20px" data-k>${br(s.nad)}</div>` : ''}<div class="cifra" data-k>${br(s.cifra)}</div>${zag ? `<div style="margin-top:36px">${zag}</div>` : ''}${tek}</div>${adr}`;
  if (sh === 'spisok') // до 4 коротких пунктов
    return `<div style="position:absolute;inset:0;background:${cv}"></div>${verh}
      <div class="niz">${zag}<ul class="sp" data-k>${(s.punkty || []).map((p) => `<li>${N.bez_zvezdy ? '<span style="display:inline-block;width:16px;height:16px;border-radius:50%;background:#fff;margin:0 24px 6px 0"></span>' : ZVEZDA(C.akcent, 44)}${br(p)}</li>`).join('')}</ul></div>${adr}`;
  if (sh === 'citata') // отзыв: короткая цитата и имя
    return `<div style="position:absolute;inset:0;background:${cv}"></div>${verh}
      <div class="niz">${N.bez_zvezdy ? '' : `<div style="margin-bottom:40px">${ZVEZDA(C.akcent, 90)}</div>`}<div class="cit" data-k>«${br(s.citata)}»</div><div class="avt">${esc(s.avtor || '')}</div>${tek}</div>${adr}`;
  if (sh === 'logo') // логотип по центру на фоне бренда: 2ГИС, Google, аватар (знак ≥80% ширины)
    return `<div style="position:absolute;inset:0;background:${cv};display:flex;align-items:center;justify-content:center"><img src="${url(B.logo)}" style="width:${s.shirina || 80}%"></div>`;
  if (sh === 'chisto') // только кадр, без текста и логотипа: обложки Google и 2ГИС
    return foto;
  // cvet – текст на цвете бренда
  return `<div style="position:absolute;inset:0;background:${cv}"></div>${N.bez_zvezdy ? '' : `<div class="bigzv">${ZVEZDA(C.akcent, 760)}</div>`}${verh}<div class="niz">${zag}${tek}</div>${adr}`;
}

const otchet = [];
const browser = await chromium.launch({ channel: 'chrome', args: ['--allow-file-access-from-files', '--disable-dev-shm-usage'] });
try {
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  for (const st of N.storis) {
    const od = path.join(dir, 'out', st.id);
    fs.mkdirSync(od, { recursive: true });
    const PAL = N.palitra || ['vtoroy', 'osnovnoy', 'olivkovyy'];
    const stc = st.cvet || PAL[N.storis.indexOf(st) % PAL.length];
    for (const [i, s] of st.slajdy.entries()) {
      s._cvet = stc;
      const html = `<!doctype html><meta charset="utf-8"><style>${css}</style><div class="s">${slajd(s)}</div>`;
      const f = path.join(dir, `.tmp-${st.id}-${i}.html`);
      fs.writeFileSync(f, html);
      await page.goto('file://' + f);
      await page.evaluate(() => document.fonts.ready);
      await page.waitForFunction(() => [...document.images].every((im) => im.complete));
      await page.waitForTimeout(150);
      // самопроверка: текст не уходит в безопасную зону и не обрезан
      const zamech = await page.evaluate(([H, POLE]) => {
        const z = [];
        for (const el of document.querySelectorAll('[data-k], .z, .t')) {
          const r = el.getBoundingClientRect();
          if (r.top < POLE + 80) z.push(`текст выше безопасной зоны: «${el.innerText.slice(0, 30)}»`);
          if (r.bottom > H - POLE + 5) z.push(`текст ниже безопасной зоны: «${el.innerText.slice(0, 30)}»`);
          if (el.scrollWidth > el.clientWidth + 2) z.push(`текст шире блока: «${el.innerText.slice(0, 30)}»`);
        }
        const bad = [...document.images].filter((im) => !im.naturalWidth).map((im) => im.src.split('/').pop());
        if (bad.length) z.push('не загрузились: ' + bad.join(', '));
        return z;
      }, [H, POLE]);
      const out = path.join(od, String(i + 1).padStart(2, '0') + '.jpg');
      await page.screenshot({ path: out, type: 'jpeg', quality: 92 });
      fs.unlinkSync(f);
      otchet.push({ storis: st.id, slajd: i + 1, fayl: path.relative(dir, out), zamechaniya: zamech });
    }
  }
} finally {
  await browser.close();
}
fs.writeFileSync(path.join(dir, 'out', 'otchet.json'), JSON.stringify(otchet, null, 1));
const plohie = otchet.filter((x) => x.zamechaniya.length);
console.log(`слайдов: ${otchet.length}, с замечаниями: ${plohie.length}`);
for (const p of plohie) console.log(`  ${p.fayl}: ${p.zamechaniya.join('; ')}`);
process.exit(plohie.length ? 2 : 0);
