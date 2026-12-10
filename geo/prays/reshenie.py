#!/usr/bin/env python3
"""Сокращение прайса по спросу: spros.json + prays-balance.json → reshenie.json, reshenie.md.
Порог на запрос в месяц: Краснодар (imp, abr) – ≥50 оставить, 10–49 слабый, <10 нет спроса;
Туапсе (adm) – ≥10 оставить, 3–9 слабый, <3 нет спроса. Слабые тоже убираем, с пометкой «можно вернуть». Нет данных – решения нет («нет данных», не ноль).
Варианты оставленной услуги сворачиваем: одна длительность (60 минут, если есть) × «1 сеанс» и самый
большой абонемент, если на «абонемент на …» есть спрос; длины волос и зоны оставляем – у них разные цены."""
import collections, json, pathlib, re
from spros import baza, KRD, TUA
from spros_zaprosy import Z, PAKETY
from fitnes_dannye import FITNES

TUT = pathlib.Path(__file__).resolve().parent
POROG = {KRD: (50, 10), TUA: (10, 3)}
# Второй проход по спа и бьюти (Артём 10.12: «бьюти и массажи многовато»)
FIT_RAZDELY = {s.split('|')[0] for s in FITNES.strip().splitlines()}
SPA_POROG = 150
DLINY = re.compile(r': (средние|длинные)( волосы)?$|: (до 20 см|до 30 см|свыше 30 см)$')
DUBLI = re.compile(r'по скрабу с обёртыванием|^Миофасциальный массаж лица и тела|^Миостимуляция (ног|рук) 30|'
                   r'^Микротоковая терапия лица и шеи|^Пилинг для сияния|^Пилинг-бустер|'
                   r'^Ламинирование, коррекция и окрашивание бровей|^Снятие (лака|гель-лака)|'
                   r'«(Баунти|Фруктовый взрыв|Мангомания)»|^Медовый массаж зонально')


def spa_prohod(p):
    """Причина убрать позицию спа или бьюти во втором проходе, пусто – оставить."""
    n, ch = p['nazvanie'], p['chastota'] or 0
    if ch < SPA_POROG:
        return f'спа и бьюти: спрос {ch} в месяц, меньше {SPA_POROG}'
    if 'премиум' in n:
        return 'премиум свёрнут в обычную позицию'
    if paket(n):
        return 'абонементы на массаж убраны'
    if DLINY.search(n):
        return 'длины свёрнуты: оставлена цена для коротких волос'
    if DUBLI.search(n):
        return 'дубль соседней позиции'
    return ''


def klass(ch, r):
    if ch is None:
        return 'нет данных'
    hi, lo = POROG[r]
    return 'оставить' if ch >= hi else 'слабый' if ch >= lo else 'убрать'


def dlit(n):
    m = re.search(r' (\d+)(–\d+)? минут', n)
    return int(m.group(1)) if m else None


def paket(n):
    m = re.search(r'абонемент на (\d+)', n)
    return int(m.group(1)) if m else 0


def main():
    sp = json.loads((TUT / 'spros.json').read_text())
    poz = json.loads((TUT / 'prays-balance.json').read_text())
    pak_spros = {z: sp.get(f'{z}|{KRD}', {}).get('chastota') for z in PAKETY}
    gr = collections.defaultdict(list)
    for p in poz:
        gr[(p['klub'], baza(p['nazvanie']))].append(p)
    out = []
    for (kl, b), vs in gr.items():
        r = TUA if kl == 'adm' else KRD
        z = Z[b]
        ch = sp.get(f'{z}|{r}', {}).get('chastota')
        k = klass(ch, r)
        dl = [dlit(v['nazvanie']) for v in vs if dlit(v['nazvanie'])]
        glavn = 60 if 60 in dl else (min(dl) if dl else None)
        pak_ok = any((pak_spros.get(pz) or 0) >= 10 and pz.split()[-1] in z for pz in PAKETY)
        maxp = max(paket(v['nazvanie']) for v in vs)
        for v in vs:
            n = v['nazvanie']
            ost = k in ('оставить', 'нет данных')
            prich = ''
            if ost and glavn and dlit(n) and dlit(n) != glavn:
                ost, prich = False, f'другая длительность, оставлена {glavn} минут'
            elif ost and paket(n) and (paket(n) != maxp or not pak_ok):
                ost, prich = False, 'абонемент свёрнут' + ('' if pak_ok else ': нет спроса на «абонемент на …»')
            elif k == 'слабый':
                prich = f'слабый спрос: {ch} в месяц, можно вернуть'
            elif not ost:
                prich = f'спроса нет: {ch} в месяц'
            o = {**v, 'zapros': z, 'region': r, 'chastota': ch, 'klass': k, 'ostavit': ost, 'prichina': prich}
            if ost and kl != 'adm' and v['razdel'] not in FIT_RAZDELY:
                pr = spa_prohod(o)
                if pr:
                    o.update(ostavit=False, prichina=pr)
            out.append(o)
    (TUT / 'reshenie.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
    xlsx(out)
    c = collections.Counter((o['klub'], o['ostavit']) for o in out)
    for kl in ('imp', 'abr', 'adm'):
        print(kl, 'было', c[(kl, True)] + c[(kl, False)], 'остаётся', c[(kl, True)])
    print('классы баз:', collections.Counter(o['klass'] for o in out))
    print('абонементы со спросом:', pak_spros)


def xlsx(out):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from sobrat import KLUBY
    wb = Workbook(); wb.remove(wb.active)
    shapka = ['Раздел', 'Название позиции', 'Описание', 'Цена, ₽', 'Единица', 'Статус', 'Что нужно от клуба',
              'Запрос Вордстата', 'Спрос в месяц', 'Почему убрали']
    for kod, imya in KLUBY.items():
        for nazv, ost in ((imya, True), (imya + ' – убрали', False)):
            ws = wb.create_sheet(nazv[:31]); ws.append(shapka)
            for c in ws[1]: c.font = Font(bold=True)
            for p in sorted([x for x in out if x['klub'] == kod and x['ostavit'] == ost], key=lambda x: -(x['chastota'] or 0)):
                ws.append([p['razdel'], p['nazvanie'], p['opisanie'], p['cena'], p['edinica'], p['status'], p['chto'],
                           p['zapros'], p['chastota'], p['prichina']])
                cvet = 'C6EFCE' if ost else ('FFEB9C' if 'вернуть' in p['prichina'] else 'F8CBAD')
                for c in ws[ws.max_row]: c.fill = PatternFill('solid', fgColor=cvet)
            for col, w in zip('ABCDEFGHIJ', (22, 56, 50, 10, 12, 18, 40, 30, 10, 36)):
                ws.column_dimensions[col].width = w
            for row in ws.iter_rows(min_row=2):
                for c in row: c.alignment = Alignment(wrap_text=True, vertical='top')
            ws.freeze_panes = 'A2'
    wb.save(TUT / 'prays-balance-po-sprosu.xlsx')


if __name__ == '__main__':
    main()
