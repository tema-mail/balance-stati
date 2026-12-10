async (page) => {
  // Одна новость в Яндекс Бизнес (проверено руками 04.12 на 13 новостях, vylozhit2.js). __POST__ подставляет vykladka.py
  const p = __POST__;
  await page.goto(p.kabinet, {waitUntil: 'domcontentloaded'}); await page.waitForTimeout(6000);
  const body0 = await page.locator('body').innerText();
  if (/Log in with ID|Войти с Яндекс ID/.test(body0) && !body0.includes('Новая публикация')) return {oshibka: 'нет входа в Яндекс – нужен вход по QR'};
  // окна Яндекса поверх формы («Будьте в курсе» – включить уведомления, 10.12) – закрыть крестиком, ни на что не соглашаясь
  for (let k = 0; k < 3; k++) {
    const x = page.locator('.CrossPlatformModal-Close');
    if (await x.count() && await x.first().isVisible()) { await x.first().click(); await page.waitForTimeout(1000); } else break;
  }
  const ulica = p.adres.split(',')[0].replace('ул. ', '').replace(' ул.', '').replace('им. ', '').trim();
  if (!body0.includes(ulica.split(' ')[0])) return {oshibka: 'кабинет не того клуба: ' + ulica};
  const nachalo = p.tekst.slice(0, 40);
  if (body0.includes(nachalo)) return {uzhe: true};
  const ta = page.locator('textarea').first(); await ta.click(); await ta.fill(p.tekst);
  if (p.files.length) await page.locator('input[type=file]').first().setInputFiles(p.files);
  let sch = '0';
  for (let k = 0; k < 40; k++) { await page.waitForTimeout(1000); sch = ((await page.locator('body').innerText()).match(/(\d)\s*\/\s*4/) || [])[1]; if (String(sch) === String(p.files.length)) break; }
  await page.waitForTimeout(1500);
  const val = await ta.inputValue();
  if (val !== p.tekst || String(sch) !== String(p.files.length)) return {oshibka: 'форма: текст ' + (val === p.tekst) + ', фото ' + sch + ' из ' + p.files.length};
  await page.getByRole('button', {name: 'Создать'}).click(); await page.waitForTimeout(6000);
  const b = await page.locator('body').innerText(); const i = b.indexOf(nachalo);
  if (i < 0) return {oshibka: 'после «Создать» в ленте не появилась'};
  const kus = b.slice(Math.max(0, i - 120), i).replace(/\s+/g, ' ');
  return {ok: true, moderaciya: kus.includes('модерац'), vremya: (kus.match(/\d\d\.\d\d\.\d{4}, \d\d:\d\d/g) || []).pop() || ''};
}
