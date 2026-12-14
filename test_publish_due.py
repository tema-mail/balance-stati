import importlib
import os
import sys


def zagruzit(tmp_path, monkeypatch):
    token = tmp_path / "token"
    token.write_text("test")
    monkeypatch.setenv("BALANCE_TILDA_TOKEN", str(token))
    sys.modules.pop("publish_due", None)
    return importlib.import_module("publish_due")


def test_status_v_zavode_blokiruet_povtornyy_vyzov_tilda(tmp_path, monkeypatch):
    p = zagruzit(tmp_path, monkeypatch)
    (tmp_path / "tilda").mkdir()
    (tmp_path / "tilda/raspisanie.tsv").write_text("statya\tuid-1\t2000-01-01 00:00\n")
    p.ROOT = tmp_path
    p.LOG = tmp_path / "tilda/opublikovano.log"
    monkeypatch.setattr(p, "uids", lambda: {"statya": "uid-1"})
    monkeypatch.setattr(p, "uzhe_vylozhena_v_zavode", lambda slug, uid: True)
    monkeypatch.setattr(p, "proverit_live", lambda slug: "https://balance-fit.ru/blog/statya")
    otmetki = []
    monkeypatch.setattr(p, "otmetit_v_zavode", lambda *a: otmetki.append(a))
    monkeypatch.setattr(p, "call", lambda *a: (_ for _ in ()).throw(AssertionError("Tilda вызвана повторно")))
    monkeypatch.setattr(sys, "argv", ["publish_due.py"])
    p.main()
    assert p.LOG.read_text() == "statya\n"
    assert otmetki == [("statya", "uid-1", "https://balance-fit.ru/blog/statya")]


def test_bez_statusa_v_zavode_publikaciya_razreshena(tmp_path, monkeypatch):
    p = zagruzit(tmp_path, monkeypatch)
    monkeypatch.setattr(p, "statya_v_zavode", lambda slug: {"tilda_uid": "uid-1", "status": "gotovo"})
    assert not p.uzhe_vylozhena_v_zavode("statya", "uid-1")


def test_den_vyhoda_beretsya_iz_zavoda(tmp_path, monkeypatch):
    """Правило Артёма 03.12: какой день стоит в заводе – в такой и выкладываем; час остаётся из расписания."""
    p = zagruzit(tmp_path, monkeypatch)
    (tmp_path / "tilda").mkdir()
    (tmp_path / "tilda/raspisanie.tsv").write_text("rano\tuid-1\t2000-01-01 14:40\npozzhe\tuid-2\t2999-01-01 16:40\n")
    p.ROOT = tmp_path
    p.LOG = tmp_path / "tilda/opublikovano.log"
    monkeypatch.setattr(p, "uids", lambda: {"rano": "uid-1", "pozzhe": "uid-2"})
    # в заводе «rano» перенесли в будущее, «pozzhe» – в прошлое
    monkeypatch.setattr(p, "den_v_zavode", lambda slug: {"rano": "2999-01-01", "pozzhe": "2000-01-02"}[slug])
    monkeypatch.setattr(p, "uzhe_vylozhena_v_zavode", lambda slug, uid: False)
    monkeypatch.setattr(p, "proverit_live", lambda slug: f"https://balance-fit.ru/blog/{slug}")
    monkeypatch.setattr(p, "otmetit_v_zavode", lambda *a: None)
    vyzovy = []
    monkeypatch.setattr(p, "call", lambda tool, a: vyzovy.append(a) or "OK")
    monkeypatch.setattr(p, "args", lambda slug, uid, date, pub="": {"slug": slug, "date": date, "pub": pub})
    monkeypatch.setattr(sys, "argv", ["publish_due.py"])
    p.main()
    assert vyzovy == [{"slug": "pozzhe", "date": "2000-01-02 16:40", "pub": "y"}]
    assert p.LOG.read_text() == "pozzhe\n"


def test_bez_zavoda_den_iz_raspisaniya(tmp_path, monkeypatch):
    p = zagruzit(tmp_path, monkeypatch)
    monkeypatch.delenv("ZAVOD_DB", raising=False)
    assert p.den_v_zavode("lyubaya") is None


def test_den_nastal_chas_ne_zhdem(tmp_path, monkeypatch):
    """Артём 14.12: выкладка раз в день – открываем всё, чей день настал, даже если час из расписания ещё впереди."""
    p = zagruzit(tmp_path, monkeypatch)
    (tmp_path / "tilda").mkdir()
    segodnya = p.datetime.now(p.TZ).strftime("%Y-%m-%d")
    (tmp_path / "tilda/raspisanie.tsv").write_text(f"segodnya\tuid-1\t{segodnya} 23:59\nzavtra\tuid-2\t2999-01-01 00:01\n")
    p.ROOT = tmp_path
    p.LOG = tmp_path / "tilda/opublikovano.log"
    monkeypatch.setattr(p, "uids", lambda: {"segodnya": "uid-1", "zavtra": "uid-2"})
    monkeypatch.setattr(p, "den_v_zavode", lambda slug: None)
    monkeypatch.setattr(p, "uzhe_vylozhena_v_zavode", lambda slug, uid: False)
    monkeypatch.setattr(p, "proverit_live", lambda slug: f"https://balance-fit.ru/blog/{slug}")
    monkeypatch.setattr(p, "otmetit_v_zavode", lambda *a: None)
    vyzovy = []
    monkeypatch.setattr(p, "call", lambda tool, a: vyzovy.append(a) or "OK")
    monkeypatch.setattr(p, "args", lambda slug, uid, date, pub="": {"slug": slug, "pub": pub})
    monkeypatch.setattr(sys, "argv", ["publish_due.py"])
    p.main()
    assert vyzovy == [{"slug": "segodnya", "pub": "y"}]
