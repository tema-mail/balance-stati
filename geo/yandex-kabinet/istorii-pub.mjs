// публикация историй: env KLUB=imperial ID=74235434041 ADR=Бородинская TOLKO=id1,id2 (пусто – все)
const fs = (await import('node:fs')).default;
const KL=process.env.KLUB, ID=process.env.ID, ADR=process.env.ADR, TOLKO=(process.env.TOLKO||'').split(',').filter(Boolean);
const N=JSON.parse(fs.readFileSync(`/home/omniadmin/tools/ya-sprav/storis/${KL}/nabor.json`,'utf8'));
for (const s of N.storis) {
  if (TOLKO.length && !TOLKO.includes(s.id)) continue;
  await pg.goto(`https://yandex.ru/sprav/${ID}/p/edit/stories/`, {waitUntil:'domcontentloaded'}); await pg.waitForTimeout(6000);
  const body = await pg.evaluate(() => document.body.innerText);
  if (!body.includes(ADR)) throw new Error('не та карточка');
  const spisok = body.slice(body.indexOf('Новая история'), body.indexOf('Пользовательское соглашение'));
  if (spisok.split('\n').includes(s.nazvanie) && !['Клубные карты','Balance спа','Balance кафе'].includes(s.nazvanie)) { console.log('уже есть', s.nazvanie); continue; }
  await pg.getByText('Новая история', {exact:true}).first().click(); await pg.waitForTimeout(3000);
  const dir=`/home/omniadmin/tools/ya-sprav/storis/${KL}/${s.id}/`;
  const f=fs.readdirSync(dir).filter(x=>/^\d\d\.jpg$/.test(x)).sort().map(x=>dir+x);
  await pg.locator('input[type=file]').last().setInputFiles(f); await pg.waitForTimeout(8000+f.length*2500);
  await pg.getByPlaceholder('Придумайте название истории').fill(s.nazvanie);
  await pg.getByPlaceholder('Придумайте текст кнопки').fill(s.knopka);
  await pg.getByPlaceholder('Вставьте ссылку').fill(s.ssylka);
  await pg.waitForTimeout(1500);
  const btn = pg.getByRole('button', {name:'Опубликовать'});
  if (await btn.isDisabled()) { console.log('СТОП: кнопка неактивна', s.id); break; }
  await btn.click();
  let ost = true;
  for (let i=0;i<20 && ost;i++) { await pg.waitForTimeout(2000); ost = await pg.evaluate(() => document.body.innerText.includes('Создать историю')); }
  const err = await pg.evaluate(() => (document.querySelector('[class*="Error"], [class*="error"]')||{}).innerText||'');
  console.log(ost ? 'ФОРМА НЕ ЗАКРЫЛАСЬ' : 'опубликовано', s.id, s.nazvanie, f.length, 'слайдов', err.slice(0,120));
  if (ost) break;
}
