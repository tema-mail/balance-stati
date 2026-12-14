import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("vykladka", Path(__file__).with_name("vykladka.py"))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def test_den_tolko_nastupivshiy():
    assert v.nastupil("2026-12-04", "2026-12-04")
    assert v.nastupil("2026-11-26", "2026-12-04")
    assert not v.nastupil("2026-12-06", "2026-12-04")      # будущее не трогаем (ошибка 04.12: 109/120/131 ушли за 2 дня)
    assert not v.nastupil(None, "2026-12-04")


def test_zagolovok_bez_filiala():
    assert v.bez_filiala("Абрикосово · Бассейн зимой: как плавать") == "Бассейн зимой: как плавать"
    assert v.bez_filiala("Просто заголовок") == "Просто заголовок"


def test_md_v_html():
    t = "Первый абзац.\n\n{img1}\n\n## Подзаголовок\n\nТекст & «кавычки».\n\n{img3}\n\nВ [блоге клуба](https://balance-fit.ru/b?utm_source=dzen&x=1)."
    h = v.md_v_html(t, ["https://x/1.jpg", "https://x/2.jpg"])
    assert h.split("\n")[0] == "<p>Первый абзац.</p>"
    assert '<p><img src="https://x/1.jpg"></p>' in h
    assert "<h2>Подзаголовок</h2>" in h
    assert "Текст &amp; «кавычки»." in h
    assert "{img3}" not in h and "2.jpg" not in h          # картинки нет – место убрали, лишнюю не ставим
    assert '<a href="https://balance-fit.ru/b?utm_source=dzen&amp;x=1">блоге клуба</a>' in h


def test_kartinki_iz_stroki_i_spiska():
    assert v.kartinki_spisok("['https://a/1.jpg', 'https://a/2.jpg']") == ["https://a/1.jpg", "https://a/2.jpg"]
    assert v.kartinki_spisok(["https://a/1.jpg"]) == ["https://a/1.jpg"]
    assert v.kartinki_spisok(None) == []


def test_vhody_dopisyvayutsya_ne_zatirayutsya():
    staryy = {"cookies": [{"name": "Session_id", "domain": ".yandex.ru", "path": "/", "value": "y"},
                          {"name": "remixsid", "domain": ".vk.ru", "path": "/", "value": "old"}], "origins": []}
    novyy = {"cookies": [{"name": "remixsid", "domain": ".vk.ru", "path": "/", "value": "new"}], "origins": []}
    o = v.obedinit_vhody(staryy, novyy)
    po = {(c["domain"], c["name"]): c["value"] for c in o["cookies"]}
    assert po == {(".yandex.ru", "Session_id"): "y", (".vk.ru", "remixsid"): "new"}   # Яндекс остался, ВК свежий


def test_vk_tekst_bez_razmetki():
    t = "Первый абзац.\n\n{img1}\n\n## Подзаголовок\n\nЗапишитесь в [клубе](https://balance-fit.ru/x?utm_source=vk).\n\n#BalanceАдмирал"
    assert v.vk_tekst(t) == ("Первый абзац.\n\nПодзаголовок\n\nЗапишитесь в клубе: https://balance-fit.ru/x?utm_source=vk."
                             "\n\n#BalanceАдмирал")


def test_avariya_raz_v_den(tmp_path, monkeypatch):
    monkeypatch.setattr(v, "PROBA", False)
    monkeypatch.setattr(v, "SOST", tmp_path)
    monkeypatch.setattr(v, "ZHURNAL", tmp_path / "zhurnal.json")
    monkeypatch.setattr(v, "otpravit_avarii", lambda: None)
    v.avariya("нет входа в Яндекс")
    v.avariya("нет входа в Яндекс")          # второй запуск таймера в тот же день – не дублируем
    v.avariya("Дзен: другое")
    assert (tmp_path / "avarii.txt").read_text().splitlines() == ["нет входа в Яндекс", "Дзен: другое"]


def test_preduprezhdenie_vhoda(tmp_path, monkeypatch):
    import json
    f = tmp_path / "vhody.json"
    f.write_text(json.dumps({"cookies": [
        {"name": "Session_id", "domain": ".yandex.ru", "value": "x", "expires": 1_000_000 + 2 * 86400},
        {"name": "Session_id", "domain": ".dzen.ru", "value": "x", "expires": 1_000_000 + 9 * 86400},
        {"name": "Session_id", "domain": ".vk.com", "value": "x", "expires": 1_000_000 + 86400},
        {"name": "yandex_login", "domain": ".yandex.ru", "value": "", "expires": 1_000_000 + 86400}]}))
    monkeypatch.setattr(v, "VHODY", f)
    assert v.srok_vhoda() == 1_000_000 + 2 * 86400          # vk и пустые куки не считаются, yandex.ru главнее дзена
    f.write_text(json.dumps({"cookies": [
        {"name": "Session_id", "domain": ".dzen.ru", "value": "x", "expires": 1},
        {"name": "Session_id", "domain": ".yandex.ru", "value": "x", "expires": 1_000_000 + 400 * 86400}]}))
    assert v.preduprezhdenie_vhoda(3, seychas=1_000_000) is None   # старая кука Дзена не будит Еву
    f.write_text(json.dumps({"cookies": [
        {"name": "Session_id", "domain": ".yandex.ru", "value": "x", "expires": 1_000_000 + 2 * 86400},
        {"name": "Session_id", "domain": ".dzen.ru", "value": "x", "expires": 1_000_000 + 9 * 86400}]}))
    assert "нужен вход по QR" in v.preduprezhdenie_vhoda(3, seychas=1_000_000)
    assert v.preduprezhdenie_vhoda(1, seychas=1_000_000) is None
    assert "истёк" in v.preduprezhdenie_vhoda(3, seychas=1_000_000 + 5 * 86400)
    f.write_text(json.dumps({"cookies": []}))
    assert v.preduprezhdenie_vhoda(3, seychas=1_000_000) is None   # нет входа – говорит сам кабинет
    monkeypatch.setattr(v, "VHODY", tmp_path / "net.json")
    assert v.srok_vhoda() is None


def test_proba_dzena_ne_pishet_v_zavod(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(v, "ZHURNAL", tmp_path / "zhurnal.json")
    monkeypatch.setattr(v, "SOST", tmp_path)
    (tmp_path / "zhurnal.json").write_text(json.dumps({"dzen": {"45": {"url": "https://dzen.ru/a/x", "otmecheno": False}}}))
    zapisi = []

    class Zv:
        sid = 2
        def get(self, put):
            return {"ploshchadki": {"dzen": {"publikacii": []}}}
        def elementy(self, kanal, den):
            return []
        def post(self, put, telo):
            zapisi.append(put)
            return 200, ""
    itog = v.dzen(Zv(), None, "2026-12-10")
    assert zapisi == [] and "отметил бы" in itog[0]


class _Zavod:
    sid = 2

    def __init__(self, elementy):
        self.e = elementy

    def get(self, put):
        return {"elementy": self.e if "mes=12" in put else []}


def test_kontrol_lovit_nevyshedshee_i_bez_ssylki(monkeypatch):
    avarii = []
    monkeypatch.setattr(v, "avariya", avarii.append)
    e = [
        {"vid": "statya", "kanal": "sayt", "data": "2026-12-13", "sostoyanie": "gotovo", "zagolovok": "Диастаз"},      # не вышла
        {"vid": "statya", "kanal": "sayt", "data": "2026-12-15", "sostoyanie": "gotovo", "zagolovok": "Завтра"},       # день не настал
        {"vid": "post", "kanal": "yandex_biznes", "data": "2026-12-10", "sostoyanie": "vyshlo", "url": None},          # без ссылки 4 дня
        {"vid": "post", "kanal": "yandex_biznes", "data": "2026-12-14", "sostoyanie": "vyshlo", "url": None},          # сегодня – ждём сутки
        {"vid": "post", "kanal": "vk", "data": "2026-12-13", "sostoyanie": "vyshlo", "url": None},                     # ВК не смотрим
        {"vid": "post", "kanal": "dzen", "data": "2026-12-01", "sostoyanie": "otkloneno"},
        {"vid": "post", "kanal": "dzen", "data": "2026-11-23", "sostoyanie": "vyshlo", "url": None},                   # старый Дзен руками – не шумим
        {"vid": "post", "kanal": "dzen", "data": "2026-12-11", "sostoyanie": "vyshlo", "url": "https://dzen.ru/a/x"},
    ]
    itog = v.kontrol(_Zavod(e), "2026-12-14")
    assert len(itog) == 2 and len(avarii) == 2
    assert "не вышло в свой день (1)" in itog[0] and "Диастаз" in itog[0] and "Завтра" not in itog[0]
    assert "ссылки нет больше 2 суток (1)" in itog[1] and "12-10" in itog[1]


def test_kontrol_molchit_kogda_vsyo_vyshlo(monkeypatch):
    avarii = []
    monkeypatch.setattr(v, "avariya", avarii.append)
    e = [{"vid": "post", "kanal": "dzen", "data": "2026-12-11", "sostoyanie": "vyshlo", "url": "https://dzen.ru/a/x"}]
    assert v.kontrol(_Zavod(e), "2026-12-14") == ["всё, что должно было выйти, вышло"] and not avarii
