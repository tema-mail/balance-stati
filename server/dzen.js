async (page) => {
  // Одна статья в Дзен (путь проверен руками 04.12 на постах 13 и 43). __STATYA__ подставляет vykladka.py
  const s = __STATYA__;
  const text = async () => (await page.locator('body').innerText());
  // 1) защита от дубля: статья с таким заголовком уже в публикациях студии – вернуть её адрес, не публиковать
  //    (04.12 проверка по публичной странице канала не нашла статью – вышел дубль; список студии надёжнее)
  await page.goto(s.studiya + '/publications', {waitUntil: 'domcontentloaded', timeout: 60000}).catch(() => {}); await page.waitForTimeout(8000);
  if (!(await text()).includes('Опубликованные')) return {oshibka: 'список публикаций студии не открылся – дубль не проверить, не публикую'};
  const est = await page.locator('a').evaluateAll((a, z) => a.filter(x => (x.innerText || '').includes(z) && /\/a\//.test(x.href)).map(x => x.href.split('?')[0]), s.zagolovok);
  if (est.length) return {uzhe: true, url: est[est.length - 1]};
  // 2) студия → «+» → «Написать статью»
  await page.goto(s.studiya, {waitUntil: 'domcontentloaded', timeout: 60000}).catch(() => {}); await page.waitForTimeout(6000);
  if (!(await text()).includes('Публикации')) return {oshibka: 'студия Дзена не открылась (нет входа?)'};
  for (let k = 0; k < 2; k++) { await page.keyboard.press('Escape'); await page.waitForTimeout(500); }
  let menu = false;
  for (const x of [1266, 1281]) { await page.mouse.click(x, 31); await page.waitForTimeout(1500); if ((await text()).includes('Написать статью')) { menu = true; break; } }
  if (!menu) return {oshibka: 'не открылось меню «+» в студии'};
  await page.getByText('Написать статью').click(); await page.waitForTimeout(6000);
  if (!/\/edit/.test(page.url())) return {oshibka: 'редактор не открылся: ' + page.url()};
  // 3) подсказка редактора мешает – закрыть; заголовок; текст вставкой HTML (картинки Дзен перезаливает сам)
  const zakryt = page.locator('[class*="close"], button[aria-label*="акрыть"]');
  if (await zakryt.count()) await zakryt.last().click({timeout: 2000}).catch(() => {});
  await page.locator('.DraftEditor-editorContainer').first().click(); await page.waitForTimeout(400);
  await page.keyboard.press('Control+A'); await page.keyboard.press('Delete');
  await page.keyboard.type(s.zagolovok, {delay: 5}); await page.keyboard.press('Enter'); await page.waitForTimeout(800);
  await page.evaluate(({html}) => {
    const dt = new DataTransfer(); dt.setData('text/html', html); dt.setData('text/plain', html.replace(/<[^>]+>/g, ''));
    document.activeElement.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
  }, {html: s.html});
  await page.waitForTimeout(15000);
  const nado = (s.html.match(/<img /g) || []).length;
  const est_img = await page.locator('.DraftEditor-root img, figure img').count();
  const pervyy = s.html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 50);
  const b = await text();
  if (!b.includes(s.zagolovok) || !b.replace(/\s+/g, ' ').includes(pervyy) || est_img < nado) return {oshibka: `черновик неполный: заголовок ${b.includes(s.zagolovok)}, картинок ${est_img} из ${nado}`, chernovik: page.url()};
  // 4) «Опубликовать» → окно → «Опубликовать»
  await page.getByRole('button', {name: 'Опубликовать'}).first().click(); await page.waitForTimeout(3500);
  await page.getByRole('button', {name: 'Опубликовать'}).last().click();
  for (let k = 0; k < 20 && !/dzen\.ru\/a\//.test(page.url()); k++) await page.waitForTimeout(1000);
  if (!/dzen\.ru\/a\//.test(page.url())) return {oshibka: 'после «Опубликовать» нет адреса статьи', chernovik: page.url()};
  return {ok: true, url: page.url().split('?')[0]};
}
