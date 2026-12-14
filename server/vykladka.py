#!/usr/bin/env python3
"""Автовыкладка Баланса с сервера claude-vps – без нейросетей и без мака (Артём 04.12.2026: «с 05.12 ты ведёшь
всё сам без пропусков»; «только с сервера»).

День выхода – только из календаря завода ([[день в заводе = день выхода]]): берём то, чей день уже наступил
(по Москве) и что ещё не вышло. Будущее не трогаем.

Браузер – тот же Chrome, что у vps-browser: скрипт ходит в его MCP на localhost:8931 (лишней памяти не нужно).
Вход в кабинеты – файл ~/.vps-browser/vykladka-vhody.json (cookies), его отдаём браузеру одноразовой раздачей
на 127.0.0.1 и после работы записываем обновлённым.

Режимы:  yandex – новости в Яндекс Бизнес трёх клубов, отметка «на модерации»;
         dzen   – статьи в Дзен, отметка «вышла» со ссылкой (если завод ждёт «да» – ссылка в журнале,
                  отметка повторяется каждым запуском, пока не пройдёт);
         sverka – ссылки вышедших новостей Яндекса после модерации (страницы карточек открывает Chrome);
         vk     – посты ВК ключом сообщества (API, без браузера: сайт ВК на сервере за капчей), фото – через
                  загрузку для сообщений (стеновая загрузка ключу сообщества закрыта), отметка «вышла» со ссылкой.
Флаг --proba – ничего не публикует, только печатает, что вышло бы.
"""
import http.server
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

DOM = Path.home()
CONF = DOM / ".config/vykladka-balans/conf.json"          # {"adres": …, "login": …, "parol": …, "sid": 2}
VHODY = DOM / ".vps-browser/vykladka-vhody.json"
SOST = DOM / ".local/state/vykladka-balans"
ZHURNAL = SOST / "zhurnal.json"
FOTO = SOST / "foto"
MCP = "http://localhost:8931/mcp"
DZEN_STUDIYA = "https://dzen.ru/profile/editor/balance_fit_ru"
DZEN_KANAL = "https://dzen.ru/balance_fit_ru"
KTO = "сервер: vykladka.py"


# ---------- чистые функции (тесты: test_vykladka.py) ----------
def segodnya() -> str:
    return datetime.now(ZoneInfo("Europe/Moscow")).strftime("%Y-%m-%d")


def nastupil(data: str | None, den: str) -> bool:
    return bool(data) and data[:10] <= den


def bez_filiala(zagolovok: str) -> str:
    """«Абрикосово · Бассейн зимой» → «Бассейн зимой» (так статья называется на площадке)."""
    return zagolovok.split(" · ", 1)[1] if " · " in zagolovok else zagolovok


def md_v_html(tekst: str, kartinki: list[str]) -> str:
    """Текст пакета завода (абзацы, «## », {img1}, [текст](адрес)) → HTML для вставки в редактор Дзена."""
    def ssylki(s: str) -> str:
        return re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)",
                      lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', s)   # текст уже экранирован целиком
    out = []
    for blok in re.split(r"\n\s*\n", tekst.strip()):
        b = blok.strip()
        m = re.fullmatch(r"\{img(\d+)\}", b)
        if m:
            i = int(m.group(1)) - 1
            if 0 <= i < len(kartinki):
                out.append(f'<p><img src="{escape(kartinki[i])}"></p>')
            continue
        if b.startswith("## "):
            out.append(f"<h2>{ssylki(escape(b[3:].strip(), quote=False))}</h2>")
        else:
            out.append("<p>" + ssylki(escape(b, quote=False)).replace("\n", "<br>") + "</p>")
    return "\n".join(out)


def obedinit_vhody(staryy: dict, novyy: dict) -> dict:
    klyuch = lambda c: (c.get("name"), c.get("domain"), c.get("path"))
    cookies = {klyuch(c): c for c in staryy.get("cookies", [])}
    cookies.update({klyuch(c): c for c in novyy.get("cookies", [])})
    origins = {o["origin"]: o for o in staryy.get("origins", [])}
    origins.update({o["origin"]: o for o in novyy.get("origins", [])})
    return {"cookies": list(cookies.values()), "origins": list(origins.values())}


def kartinki_spisok(x) -> list[str]:
    if isinstance(x, list):
        return [str(k) for k in x]
    if isinstance(x, str) and x.strip().startswith("["):
        return re.findall(r"https://[^'\"\s,\]]+", x)
    return []


def vk_tekst(tekst: str) -> str:
    """Текст пакета → текст поста ВК: ВК не понимает разметку – места картинок убрать, «## » снять,
    [текст](адрес) → «текст: адрес»."""
    out = []
    for blok in re.split(r"\n\s*\n", tekst.strip()):
        b = blok.strip()
        if re.fullmatch(r"\{img\d+\}", b):
            continue
        b = b[3:].strip() if b.startswith("## ") else b
        out.append(re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r"\1: \2", b))
    return "\n\n".join(out)


# ---------- журнал ----------
def zhurnal() -> dict:
    try:
        return json.loads(ZHURNAL.read_text())
    except (OSError, ValueError):
        return {}


def zapisat_zhurnal(z: dict) -> None:
    SOST.mkdir(parents=True, exist_ok=True)
    t = ZHURNAL.with_suffix(".tmp")
    t.write_text(json.dumps(z, ensure_ascii=False, indent=1))
    t.replace(ZHURNAL)


# ---------- авария: бот Евы, ночью 01–07 НСК копим до утра ----------
PROBA = "--proba" in sys.argv


def avariya(chto: str) -> None:
    print("АВАРИЯ:", chto, file=sys.stderr)
    if PROBA:   # проба ничего не шлёт и не копит
        return
    z = zhurnal()
    den, uzhe = segodnya(), z.get("avarii_dnya", {})
    if uzhe.get("den") != den:
        uzhe = {"den": den, "bylo": []}
    if chto in uzhe["bylo"]:   # та же авария сегодня уже ушла – таймер 4 раза в день не спамит Еве
        return
    uzhe["bylo"].append(chto)
    z["avarii_dnya"] = uzhe
    zapisat_zhurnal(z)
    SOST.mkdir(parents=True, exist_ok=True)
    ochered = SOST / "avarii.txt"
    with ochered.open("a") as f:
        f.write(chto + "\n")
    otpravit_avarii()


def srok_vhoda(vhody: Path | None = None) -> float | None:
    """Самый ранний срок куки входа Яндекс ID (Session_id на yandex.ru / dzen.ru) из файла входа, unix-время.
    Нет куки – None (тогда кабинет сам скажет «нет входа»)."""
    try:
        d = json.loads((vhody or VHODY).read_text())
    except (OSError, ValueError):
        return None
    kuki = [c for c in d.get("cookies", [])
            if c.get("name") == "Session_id" and c.get("value") and (c.get("expires") or 0) > 0]
    # главный вход – Яндекс ID на yandex.ru; старая кука Дзена в файле остаётся после выхода (10.12) и не в счёт
    glavnye = [c["expires"] for c in kuki if c.get("domain", "").lstrip(".").startswith("yandex.")]
    prochie = [c["expires"] for c in kuki if "dzen." in c.get("domain", "")]
    sroki = glavnye or prochie
    return min(sroki) if sroki else None


def preduprezhdenie_vhoda(dney: int = 3, seychas: float | None = None) -> str | None:
    """Вход Яндекса кончится через dney дней или раньше – текст аварии, чтобы QR сделали заранее (07.12 вход истёк
    молча, Яндекс и Дзен стояли до 10.12)."""
    srok = srok_vhoda()
    seychas = time.time() if seychas is None else seychas
    if srok is None or srok - seychas > dney * 86400:
        return None
    kogda = datetime.fromtimestamp(srok, ZoneInfo("Europe/Moscow")).strftime("%d.%m %H:%M МСК")
    if srok <= seychas:
        return f"вход в Яндекс ID на сервере истёк {kogda} – нужен вход по QR, Яндекс Карты и Дзен стоят"
    return f"вход в Яндекс ID на сервере кончается {kogda} – нужен вход по QR заранее, иначе встанут Яндекс Карты и Дзен"


def otpravit_avarii() -> None:
    ochered = SOST / "avarii.txt"
    h = datetime.now(ZoneInfo("Asia/Novosibirsk")).hour
    if not ochered.exists() or 1 <= h < 7:
        return
    tekst = ochered.read_text().strip()
    if not tekst:
        return
    c = DOM / ".config/koordinator-bot/"
    try:
        tok, chat = (c / "token").read_text().strip(), (c / "owner_id").read_text().strip()
        d = urllib.parse.urlencode({"chat_id": chat, "text": "Ева ⚠ Баланс, выкладка с сервера:\n" + tekst}).encode()
        urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", d, timeout=30)
        ochered.unlink()
    except Exception as e:  # не доставили – останется в очереди до следующего запуска
        print("бот Евы не доставил:", type(e).__name__, file=sys.stderr)


# ---------- завод ----------
class Zavod:
    def __init__(self):
        c = json.loads(CONF.read_text())
        self.adres, self.sid = c["adres"].rstrip("/"), int(c.get("sid", 2))
        self.cookie = ""
        r = self._zapros("POST", "/v1/login", {"login": c["login"], "parol": c["parol"]}, s_otvetom=True)
        self.cookie = "; ".join(x.split(";", 1)[0] for x in r.headers.get_all("Set-Cookie") or [])
        if not self.cookie:
            raise RuntimeError("завод не дал вход")

    def _zapros(self, metod, put, telo=None, s_otvetom=False):
        req = urllib.request.Request(self.adres + put, method=metod,
                                     data=json.dumps(telo).encode() if telo is not None else None,
                                     headers={"Content-Type": "application/json", "Cookie": self.cookie})
        r = urllib.request.urlopen(req, timeout=60)
        return r if s_otvetom else json.loads(r.read() or b"{}")

    def get(self, put):
        return self._zapros("GET", put)

    def post(self, put, telo) -> tuple[int, str]:
        try:
            r = self._zapros("POST", put, telo, s_otvetom=True)
            return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def elementy(self, kanal: str, den: str) -> list[dict]:
        """Посты канала из календаря, чей день наступил и что ещё не вышло (текущий и прошлый месяц)."""
        g, m = int(den[:4]), int(den[5:7])
        mesyacy = [(g, m), (g - 1, 12) if m == 1 else (g, m - 1)]
        out = []
        for gg, mm in mesyacy:
            for e in self.get(f"/v1/kalendar/{self.sid}?god={gg}&mes={mm}").get("elementy", []):
                if e["vid"] == "post" and e["kanal"] == kanal and nastupil(e["data"], den) and not e.get("url") \
                        and e.get("sostoyanie") not in ("vyshlo", "otkloneno"):
                    out.append(e)
        return sorted(out, key=lambda e: e["data"])


# ---------- браузер (MCP vps-browser) ----------
class Brauzer:
    def __init__(self):
        self.sessiya = None
        self.nomer = 0
        r = self._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                     "clientInfo": {"name": "vykladka-balans", "version": "1"}})
        self._rpc("notifications/initialized", None, uvedomlenie=True)
        self._razdacha_vhoda()

    def _rpc(self, metod, params, uvedomlenie=False, taymaut=300):
        self.nomer += 1
        telo = {"jsonrpc": "2.0", "method": metod, **({} if uvedomlenie else {"id": self.nomer})}
        if params is not None:
            telo["params"] = params
        h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.sessiya:
            h["mcp-session-id"] = self.sessiya
        r = urllib.request.urlopen(urllib.request.Request(MCP, json.dumps(telo).encode(), h), timeout=taymaut)
        self.sessiya = self.sessiya or r.headers.get("mcp-session-id")
        tekst = r.read().decode()
        if uvedomlenie:
            return None
        for stroka in tekst.split("\n"):   # не splitlines: он режет и по \u2028 внутри JSON
            if stroka.startswith("data:"):
                d = json.loads(stroka[5:])
                if d.get("id") == self.nomer:
                    if "error" in d:
                        raise RuntimeError(f"MCP: {d['error']}")
                    return d["result"]
        return json.loads(tekst)["result"] if tekst.strip().startswith("{") else None

    def kod(self, js: str, taymaut=300):
        """Выполнить async (page) => {…} в Chrome; вернуть результат JSON-ом (или текст ошибки)."""
        r = self._rpc("tools/call", {"name": "browser_run_code_unsafe", "arguments": {"code": js}}, taymaut=taymaut)
        tekst = "\n".join(c.get("text", "") for c in r.get("content", []))
        if r.get("isError") or "### Error" in tekst:
            raise RuntimeError(tekst[:600])
        m = re.search(r"### Result\n(.*?)(\n### |\Z)", tekst, re.S)
        try:
            return json.loads(m.group(1).strip()) if m else None
        except ValueError:
            return m.group(1).strip()

    def _razdacha_vhoda(self):
        """Cookies из файла входов – браузеру через 127.0.0.1 и одноразовый путь; значения в вывод не попадают."""
        put = "/" + secrets.token_urlsafe(16)
        dannye = VHODY.read_bytes()

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                ok = self.path == put
                self.send_response(200 if ok else 404)
                self.end_headers()
                if ok:
                    self.wfile.write(dannye)

            def log_message(self, *a):
                pass

        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.handle_request, daemon=True).start()
        n = self.kod("async (page) => { const r = await page.request.get('http://127.0.0.1:%d%s'); const s = await r.json();"
                     " await page.context().addCookies(s.cookies); return s.cookies.length; }" % (srv.server_port, put))
        srv.server_close()
        if not n:
            raise RuntimeError("вход в кабинеты не подгрузился")

    def sohranit_vhod(self):
        """Дописать свежие cookies к файлу входов, не затирая чужие сайты (04.12 сохранение из нового сеанса
        затёрло Яндекс и Дзен). Свежая cookie заменяет старую с тем же именем, доменом и путём."""
        novyy = VHODY.with_suffix(".novyy.json")
        self.kod("async (page) => { const s = await page.context().storageState({path: %s}); return s.cookies.length; }"
                 % json.dumps(str(novyy)))
        VHODY.write_text(json.dumps(obedinit_vhody(json.loads(VHODY.read_text()), json.loads(novyy.read_text()))))
        novyy.unlink()
        os.chmod(VHODY, 0o600)

    def zakryt(self):
        if self.sessiya:
            try:
                urllib.request.urlopen(urllib.request.Request(MCP, method="DELETE", headers={"mcp-session-id": self.sessiya}),
                                       timeout=20)
            except Exception:
                pass


def skachat(url: str) -> str:
    FOTO.mkdir(parents=True, exist_ok=True)
    p = FOTO / re.sub(r"[^\w.-]", "_", url.rsplit("/", 1)[-1])
    if not p.exists():
        urllib.request.urlretrieve(url, p)
    return str(p)


JS_YANDEX = Path(__file__).with_name("yandex.js").read_text() if Path(__file__).with_name("yandex.js").exists() else ""
JS_DZEN = Path(__file__).with_name("dzen.js").read_text() if Path(__file__).with_name("dzen.js").exists() else ""


# ---------- каналы ----------
def yandex(zv: Zavod, br: Brauzer | None, den: str) -> list[str]:
    d = zv.get(f"/v1/yandex-karty/{zv.sid}/gotovo")
    itog = []
    for p in d.get("posty", []):
        if not nastupil(p.get("data"), den):
            continue
        f = p.get("filial") or {}
        post = {"id": p["id"], "kabinet": f.get("kabinet"), "adres": f.get("adres", ""), "tekst": p["tekst"],
                "files": [skachat(u) for u in kartinki_spisok(p.get("kartinki"))[:4]]}
        if not br:
            itog.append(f"проба: Яндекс {p['id']} {p['data']} {p.get('zagolovok', '')[:60]}")
            continue
        r = br.kod(JS_YANDEX.replace("__POST__", json.dumps(post, ensure_ascii=False)), taymaut=180)
        if not isinstance(r, dict) or not (r.get("ok") or r.get("uzhe")):
            avariya(f"Яндекс, пост {p['id']} ({p['data']}): {r}")
            break
        kod, otvet = zv.post(f"/v1/yandex-karty/publikaciya/{p['id']}/vylozheno",
                             {"status": "vyshla", "kto": KTO, "snimok": f"лента кабинета {r.get('vremya') or ''}"})   # отметка сразу; ссылку ставит сверка через сутки
        itog.append(f"Яндекс {p['id']} {p['data']}: {'уже был в ленте' if r.get('uzhe') else 'опубликован'}, завод {kod}")
        if kod != 200:
            avariya(f"Яндекс {p['id']} выложен, но завод не принял отметку: {kod} {otvet[:200]}")
    return itog


def dzen(zv: Zavod, br: Brauzer | None, den: str) -> list[str]:
    z = zhurnal().setdefault("dzen", {})
    pub = {x["zagolovok"]: x for x in zv.get(f"/v1/ploshchadki/{zv.sid}")["ploshchadki"]["dzen"]["publikacii"]}
    itog = []
    for e in zv.elementy("dzen", den):
        p = pub.get(e["zagolovok"])
        if not p or p["status"] in ("vyshla", "otklonena", "proverena"):
            continue
        klyuch = str(p["id"])
        if klyuch in z and not z[klyuch].get("url"):
            # метка «в работе» без ссылки: прошлый запуск оборвался посреди публикации – повторно не публикуем
            if not z[klyuch].get("soobshcheno"):
                z[klyuch]["soobshcheno"] = True
                avariya(f"Дзен {klyuch}: прошлый запуск оборвался на публикации – проверить студию руками, повтор не делаю")
            continue
        if klyuch not in z:
            el = zv.get(f"/v1/kalendar/element/{e['id']}")
            zag = bez_filiala(e["zagolovok"])
            html = md_v_html(el.get("tekst") or "", kartinki_spisok(el.get("kartinki")))
            if not br:
                itog.append(f"проба: Дзен {p['id']} {e['data']} «{zag}», {len(html)} знаков HTML")
                continue
            z[klyuch] = {"v_rabote": time.time()}
            vse = zhurnal(); vse["dzen"] = z; zapisat_zhurnal(vse)
            r = br.kod(JS_DZEN.replace("__STATYA__", json.dumps({"zagolovok": zag, "html": html, "studiya": DZEN_STUDIYA,
                                                                  "kanal": DZEN_KANAL}, ensure_ascii=False)), taymaut=240)
            if not isinstance(r, dict) or not str(r.get("url", "")).startswith("https://dzen.ru/a/"):
                avariya(f"Дзен, пост {p['id']} ({e['data']}): {r}")
                break
            z[klyuch] = {"url": r["url"], "ts": time.time(), "otmecheno": False}
            vse = zhurnal(); vse["dzen"] = z; zapisat_zhurnal(vse)
            itog.append(f"Дзен {p['id']} {e['data']}: {'уже был на канале' if r.get('uzhe') else 'опубликован'} {r['url']}")
    # отметки в заводе – в т.ч. повтор для тех, где завод ждал «да»
    for klyuch, zap in z.items():
        if zap.get("otmecheno") or not zap.get("url"):
            continue
        if not br:   # проба в завод не пишет (10.12 проба Дзена поставила отметку 45)
            itog.append(f"проба: Дзен {klyuch} – отметил бы в заводе «вышла» {zap['url']}")
            continue
        kod, otvet = zv.post(f"/v1/ploshchadki/publikaciya/{klyuch}", {"status": "vyshla", "url": zap["url"]})
        if kod == 200:
            zap["otmecheno"] = True
            itog.append(f"Дзен {klyuch}: отмечено в заводе «вышла» {zap['url']}")
        elif "да" in otvet and not zap.get("zhdyot_da_soobshcheno"):
            zap["zhdyot_da_soobshcheno"] = True
            avariya(f"Дзен {klyuch} вышел ({zap['url']}), но завод ждёт «да» на пакет – отметка встанет после «да»")
        elif "да" not in otvet:
            avariya(f"Дзен {klyuch}: завод не принял отметку {kod} {otvet[:200]}")
    vse = zhurnal(); vse["dzen"] = z; zapisat_zhurnal(vse)
    return itog


VK_KLYUCHI = DOM / ".config/vk-klyuchi/klyuchi.json"     # {gruppa: {id, klyuch, prava}}, 600
VK_GRUPPA = "balance_krd"


class Vk:
    """API ВК ключом сообщества. Ключ – только в запросе, в вывод и журнал не попадает."""
    def __init__(self, gruppa: str = VK_GRUPPA):
        k = json.loads(VK_KLYUCHI.read_text())[gruppa]
        self.gid, self._tok = int(k["id"]), k["klyuch"]

    def api(self, metod: str, **p):
        p.update(access_token=self._tok, v="5.199")
        r = json.loads(urllib.request.urlopen("https://api.vk.com/method/" + metod,
                                              urllib.parse.urlencode(p).encode(), timeout=60).read())
        if "error" in r:
            raise RuntimeError(f"ВК {metod}: {r['error'].get('error_code')} {r['error'].get('error_msg')}")
        return r["response"]

    def foto(self, put: str) -> str:
        """Фото → вложение photo<owner>_<id>_<key>. Поле формы – file (с полем photo ВК отвечает 405)."""
        srv = self.api("photos.getMessagesUploadServer")
        b = secrets.token_hex(16)
        telo = (f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="foto.jpg"\r\n'
                f"Content-Type: image/jpeg\r\n\r\n").encode() + Path(put).read_bytes() + f"\r\n--{b}--\r\n".encode()
        up = json.loads(urllib.request.urlopen(urllib.request.Request(
            srv["upload_url"], telo, {"Content-Type": "multipart/form-data; boundary=" + b}), timeout=120).read())
        if not up.get("photo") or up["photo"] == "[]":
            raise RuntimeError("ВК не принял фото")
        ph = self.api("photos.saveMessagesPhoto", photo=up["photo"], server=up["server"], hash=up["hash"])[0]
        return f"photo{ph['owner_id']}_{ph['id']}" + (f"_{ph['access_key']}" if ph.get("access_key") else "")

    def post(self, tekst: str, vlozheniya: list[str]) -> str:
        r = self.api("wall.post", owner_id=-self.gid, from_group=1, message=tekst, attachments=",".join(vlozheniya))
        return f"https://vk.com/wall-{self.gid}_{r['post_id']}"


def vk(zv: Zavod, den: str, proba: bool) -> list[str]:
    """Посты ВК. Ключ сообщества не читает стену (wall.get закрыт) – защита от дубля только журналом:
    метка «в работе» ставится до публикации, без ссылки повтор не делаем (урок Дзена 04.12)."""
    z = zhurnal().setdefault("vk", {})
    pub = {x["zagolovok"]: x for x in zv.get(f"/v1/ploshchadki/{zv.sid}")["ploshchadki"]["vk"]["publikacii"]}
    itog, api = [], None
    for e in zv.elementy("vk", den):
        p = pub.get(e["zagolovok"])
        if not p or p["status"] in ("vyshla", "otklonena", "proverena"):
            continue
        klyuch = str(p["id"])
        if klyuch in z and not z[klyuch].get("url"):
            if not z[klyuch].get("soobshcheno"):
                z[klyuch]["soobshcheno"] = True
                avariya(f"ВК {klyuch}: прошлый запуск оборвался на публикации – проверить стену руками, повтор не делаю")
            continue
        if klyuch in z:
            continue
        el = zv.get(f"/v1/kalendar/element/{e['id']}")
        tekst = vk_tekst(el.get("tekst") or "")
        kart = kartinki_spisok(el.get("kartinki"))[:10]
        if proba:
            itog.append(f"проба: ВК {klyuch} {e['data']} «{e['zagolovok'][:50]}», {len(tekst)} знаков, фото {len(kart)}")
            continue
        if not tekst.strip():
            avariya(f"ВК {klyuch}: пустой текст в заводе")
            continue
        api = api or Vk()
        z[klyuch] = {"v_rabote": time.time()}
        vse = zhurnal(); vse["vk"] = z; zapisat_zhurnal(vse)
        try:
            url = api.post(tekst, [api.foto(skachat(u)) for u in kart])
        except Exception as ex:
            # до wall.post ничего не вышло – метку снимаем, следующий запуск повторит; после – оставляем
            if "wall.post" not in str(ex):
                z.pop(klyuch, None)
            vse = zhurnal(); vse["vk"] = z; zapisat_zhurnal(vse)
            avariya(f"ВК {klyuch} ({e['data']}): {str(ex)[:300]}")
            break
        z[klyuch] = {"url": url, "ts": time.time(), "otmecheno": False}
        vse = zhurnal(); vse["vk"] = z; zapisat_zhurnal(vse)
        itog.append(f"ВК {klyuch} {e['data']}: опубликован {url}")
    for klyuch, zap in z.items():
        if zap.get("otmecheno") or not zap.get("url"):
            continue
        if proba:   # проба в завод не пишет
            itog.append(f"проба: ВК {klyuch} – отметил бы в заводе «вышла» {zap['url']}")
            continue
        kod, otvet = zv.post(f"/v1/ploshchadki/publikaciya/{klyuch}", {"status": "vyshla", "url": zap["url"]})
        if kod == 200:
            zap["otmecheno"] = True
            itog.append(f"ВК {klyuch}: отмечено в заводе «вышла» {zap['url']}")
        elif not zap.get("oshibka_soobshchena"):
            zap["oshibka_soobshchena"] = True
            avariya(f"ВК {klyuch} вышел ({zap['url']}), завод не принял отметку: {kod} {otvet[:200]}")
    if not proba:
        vse = zhurnal(); vse["vk"] = z; vse.pop("vk_soobshcheno", None); zapisat_zhurnal(vse)
    return itog


def kontrol(zv, den: str, dney_bez_ssylki: int = 2) -> list[str]:
    """Раз в день после выкладки: что должно было выйти и не вышло, что вышло и осталось без ссылки. ВК не смотрим."""
    g, m = int(den[:4]), int(den[5:7])
    granica = (datetime.strptime(den, "%Y-%m-%d") - timedelta(days=dney_bez_ssylki)).strftime("%Y-%m-%d")
    ne_vyshlo, bez_ssylki = [], []
    for gg, mm in [(g - 1, 12) if m == 1 else (g, m - 1), (g, m)]:
        for e in zv.get(f"/v1/kalendar/{zv.sid}?god={gg}&mes={mm}").get("elementy", []):
            if e.get("kanal") == "vk" or not nastupil(e.get("data"), den) or e.get("sostoyanie") == "otkloneno":
                continue
            imya = f"{e.get('kanal') or e.get('vid')} {str(e.get('data'))[5:10]} «{(e.get('zagolovok') or '')[:40]}»"
            if e.get("sostoyanie") != "vyshlo":
                ne_vyshlo.append(imya)
            elif e.get("kanal") == "yandex_biznes" and not e.get("url") and str(e.get("data"))[:10] <= granica:   # только Яндекс: там отметка раньше ссылки
                bez_ssylki.append(imya)
    itog = []
    if ne_vyshlo:
        itog.append(f"не вышло в свой день ({len(ne_vyshlo)}): " + "; ".join(ne_vyshlo[:8]))
    if bez_ssylki:
        itog.append(f"отмечено «вышла», но ссылки нет больше {dney_bez_ssylki} суток ({len(bez_ssylki)}): " + "; ".join(bez_ssylki[:8]))
    for s in itog:
        avariya("контроль Баланса: " + s)
    return itog or ["всё, что должно было выйти, вышло"]


def sverka(br: Brauzer | None) -> list[str]:
    """Ссылки на вышедшие новости Яндекса: задание и разбор – модулем завода, страницы – серверным Chrome."""
    run = ["sudo", "-n", "-u", "zavod", "env", "PYTHONPATH=/opt/zavod/app", "/opt/zavod/venv/bin/python", "-m",
           "engine.sverka_ssylok", "/opt/zavod/data/zavod.db"]
    zad = json.loads(subprocess.run(run + ["zadanie"], capture_output=True, text=True, check=True).stdout)
    if not br:
        return [f"проба: сверка, карточек {len(zad.get('yandex', []))}"]
    razbor = ["sudo", "-n", "-u", "zavod", "env", "PYTHONPATH=/opt/zavod/app", "/opt/zavod/venv/bin/python", "-c",
              "import sys,json; from engine.sverka_ssylok import razobrat; print(json.dumps(razobrat(sys.stdin.read()), ensure_ascii=False))"]
    for k in zad.get("yandex", []):
        html = br.kod("async (page) => { await page.goto(%s, {waitUntil: 'domcontentloaded'}); await page.waitForTimeout(6000);"
                      " return await page.content(); }" % json.dumps(f"https://yandex.ru/maps/org/balance/{k['org']}/posts/"))
        k["novosti"] = json.loads(subprocess.run(razbor, input=str(html), capture_output=True, text=True, check=True).stdout)
    karty = subprocess.run(run + ["primenit"], input=json.dumps(zad, ensure_ascii=False), capture_output=True, text=True, check=True).stdout
    if zad.get("yandex") and all(k["novosti"] is None for k in zad["yandex"]):
        avariya("сверка: Яндекс не отдал страницы карточек – ссылки не сверены")
    return [f"сверка: {karty.strip()[:300]}"]


def main(argv: list[str]) -> int:
    rezhim = argv[1] if len(argv) > 1 else ""
    proba = "--proba" in argv
    if rezhim not in ("yandex", "dzen", "sverka", "vk", "kontrol"):
        print(__doc__)
        return 2
    den = segodnya()
    otpravit_avarii()
    br = None
    try:
        zv = Zavod() if rezhim != "sverka" else None
        if not proba and rezhim not in ("vk", "kontrol"):
            br = Brauzer()
        if rezhim == "yandex":
            if (pr := preduprezhdenie_vhoda()):
                avariya(pr)
            itog = yandex(zv, br, den)
        elif rezhim == "dzen":
            itog = dzen(zv, br, den)
        elif rezhim == "vk":
            itog = vk(zv, den, proba)
        elif rezhim == "kontrol":
            itog = kontrol(zv, den)
        else:
            itog = sverka(br)
        if br:
            br.sohranit_vhod()
    except Exception as e:
        avariya(f"{rezhim}: {type(e).__name__}: {str(e)[:300]}")
        return 1
    finally:
        if br:
            br.zakryt()
    print(f"{datetime.now():%F %T} {rezhim} день {den}: " + ("; ".join(itog) if itog else "нечего выкладывать"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
