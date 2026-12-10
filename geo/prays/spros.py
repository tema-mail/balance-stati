#!/usr/bin/env python3
"""Спрос Вордстата (XMLRiver) для услуг прайса Balance: Краснодар (35) – все запросы, Туапсе (1058) – услуги Адмирала.
  python3 spros.py --smeta   – сколько обращений и рублей
  python3 spros.py           – снять (кэш ws-raw/, один поток), собрать spros.json
Образец – ~/Sites/teyes-keysy/scripts/spros.py. Тариф 25 ₽ за 1000. Ошибка провайдера – «нет данных», не ноль."""
import hashlib, json, pathlib, re, subprocess, sys, time, urllib.parse
from spros_zaprosy import Z, PAKETY

TUT = pathlib.Path(__file__).resolve().parent
RAW = TUT / 'ws-raw'; RAW.mkdir(exist_ok=True)
CENA_ZA_1000, LIMIT_RUB = 25.0, 30.0
KRD, TUA = '35', '1058'


def baza(n):
    n = re.sub(r' – (1 сеанс|1 процедура|абонемент на \d+ (сеансов|процедур))$', '', n)
    n = re.sub(r' \d+(–\d+)? минут$', '', n)
    n = re.sub(r': (короткие|средние|длинные)( волосы)?$', '', n)
    return re.sub(r': (до \d+ см|свыше 30 см|30 см и длиннее)$', '', n)


def plan():
    poz = json.loads((TUT / 'prays-balance.json').read_text())
    para = set()
    for p in poz:
        z = Z[baza(p['nazvanie'])]
        para.add((z, TUA if p['klub'] == 'adm' else KRD))
    para |= {(z, KRD) for z in PAKETY}
    return poz, sorted(para)


def fayl(z, r):
    return RAW / (hashlib.sha1(f'{z}|{r}'.encode()).hexdigest()[:16] + '.json')


def env():
    t = pathlib.Path('~/.config/xmlriver/xmlriver.env').expanduser().read_text()
    return dict(re.findall(r'^(\w+)="?([^"\n]*)"?$', t, re.M))


def snyat(z, r, schet):
    f = fayl(z, r)
    if f.exists():
        return json.loads(f.read_text())
    e = env()
    url = 'https://xmlriver.com/wordstat/new/json?' + urllib.parse.urlencode(
        {'user': e['XMLRIVER_USER'], 'key': e['XMLRIVER_KEY'], 'query': z, 'regions': r})
    d = {}
    for _ in range(2):
        if schet['n'] * CENA_ZA_1000 / 1000 >= LIMIT_RUB:
            return {'query': z, 'region': r, 'error': 'потолок трат'}
        schet['n'] += 1
        out = subprocess.run(['curl', '-sS', '--max-time', '120', '-K', '-'], input=f'url = "{url}"', capture_output=True, text=True)
        try:
            d = json.loads(out.stdout) if out.returncode == 0 else {}
        except ValueError:
            d = {}
        if 'popular' in d:
            res = {'query': z, 'region': r, 'taken': time.strftime('%Y-%m-%d %H:%M'), 'totalValue': d.get('totalValue'),
                   'popular': [{'text': x['text'], 'value': int(x['value'])} for x in d['popular']]}
            f.write_text(json.dumps(res, ensure_ascii=False))
            return res
        time.sleep(4)
    return {'query': z, 'region': r, 'error': str(d)[:160] or 'пустой ответ'}


def chislo(o, z):
    if 'error' in o:
        return None
    pop = o.get('popular') or []
    if not pop:
        return 0
    return pop[0]['value'] if len(pop[0]['text'].split()) <= len(z.split()) else pop[0]['value']


def main():
    poz, para = plan()
    nado = [p for p in para if not fayl(*p).exists()]
    print(f'пар {len(para)}, снять {len(nado)} ≈ {len(nado) * CENA_ZA_1000 / 1000:.2f} ₽', flush=True)
    if '--smeta' in sys.argv:
        return
    schet, itog = {'n': 0}, {}
    for i, (z, r) in enumerate(para, 1):
        o = snyat(z, r, schet)
        itog[f'{z}|{r}'] = {'zapros': z, 'region': r, 'chastota': chislo(o, z), 'oshibka': o.get('error'),
                            'hvosty': [(x['text'], x['value']) for x in (o.get('popular') or [])[:8]]}
        if i % 25 == 0:
            print(i, 'из', len(para), 'обращений', schet['n'], flush=True)
    (TUT / 'spros.json').write_text(json.dumps(itog, ensure_ascii=False, indent=1))
    osh = [k for k, v in itog.items() if v['chastota'] is None]
    print('готово, обращений', schet['n'], f'≈ {schet["n"] * CENA_ZA_1000 / 1000:.2f} ₽, без данных', len(osh), osh[:10])


if __name__ == '__main__':
    main()
