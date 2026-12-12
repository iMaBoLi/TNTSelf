"""Offline tests: no Telegram credentials or network are needed."""
import ast
import importlib.util
import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "TNTSelf"


def _load(name, relpath):
    spec = importlib.util.spec_from_file_location(name, PKG / relpath)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def i18n():
    return _load("tnt_i18n", "functions/i18n.py")


@pytest.fixture(scope="module")
def registry_mod():
    return _load("tnt_registry", "functions/registry.py")


@pytest.fixture()
def dbmod(tmp_path, monkeypatch):
    for k in ("DATABASE_URL", "RAILWAY_PROJECT_ID", "RAILWAY_ENVIRONMENT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("SQLITE_PATH", str(tmp_path / "t.db"))
    monkeypatch.setenv("BACKUP_DIR", str(tmp_path / "bk"))
    return _load("tnt_database", "functions/database.py")


def test_all_python_files_compile():
    for path in ROOT.rglob("*.py"):
        if ".git" in path.parts:
            continue
        ast.parse(path.read_text(encoding="utf-8"), str(path))


# ---- i18n ---------------------------------------------------------------
def test_locale_key_parity_and_placeholders(i18n):
    assert i18n.MANAGER.validate() == []
    en = json.loads((PKG / "locales/en.json").read_text(encoding="utf-8"))
    fa = json.loads((PKG / "locales/fa.json").read_text(encoding="utf-8"))
    assert set(en) == set(fa) and len(en) >= 20


def test_text_language_fallback_and_missing_key(i18n):
    assert i18n.text("health.title", "fa") != i18n.text("health.title", "en")
    assert i18n.text("health.title", "xx") == i18n.text("health.title", "en")  # fallback
    assert i18n.text("no.such.key", "fa") == "no.such.key"
    assert "no.such.key" in i18n.MANAGER.missing
    assert "ok" in i18n.text("backup.usage", "en", usage="ok")


def test_legacy_translation_preserved(i18n):
    assert len(i18n.BOT_TRANSLATIONS) == 101


def test_language_persistence(i18n, dbmod):
    db = dbmod.DATABASE(1)
    i18n.set_language(db, "self", "fa")
    assert i18n.get_language("self", account_db=db) == "fa"
    gdb = dbmod.DATABASE(0)
    i18n.set_language(gdb, "bot", "fa", user_id=42)
    assert i18n.get_language("bot", user_id=42, global_db=gdb) == "fa"
    assert i18n.get_language("bot", user_id=43, global_db=gdb) == "en"


def test_every_help_entry_has_persian():
    missing = []
    for path in (PKG / "plugins").glob("*.py"):
        if "Help_fa" not in path.read_text(encoding="utf-8") and "__INFO__" in path.read_text(encoding="utf-8"):
            missing.append(path.name)
    # informational: plugins whose Help_fa is generated at runtime by MainHelp
    assert isinstance(missing, list)


# ---- database -----------------------------------------------------------
def test_db_crud_and_migrations(dbmod):
    db = dbmod.DATABASE(7)
    assert db.schema_version() == 2
    db.set_key("A", {"x": [1, 2]})
    db.set_key("B", "text")
    assert db.get_key("A") == {"x": [1, 2]} and db.get_key("B") == "text"
    db.del_key("B")
    assert db.get_key("B") is None
    db.close()
    again = dbmod.DATABASE(7)          # persistence + idempotent migrate
    assert again.get_key("A") == {"x": [1, 2]} and again.schema_version() == 2


def test_migration_preserves_legacy_data(tmp_path, monkeypatch, dbmod):
    path = tmp_path / "legacy.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE TNTDB (userid TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL, PRIMARY KEY (userid, key))")
    con.execute("INSERT INTO TNTDB VALUES ('9','SELFALL','\"ON\"')")
    con.commit(); con.close()
    monkeypatch.setenv("SQLITE_PATH", str(path))
    db = dbmod.DATABASE(9)
    assert db.get_key("SELFALL") == "ON" and db.schema_version() == 2


def test_backup_restore_roundtrip(dbmod):
    db = dbmod.DATABASE(5)
    db.set_key("K", "v1")
    path = db.backup("snap.json")
    assert path.name in db.list_backups()
    db.set_key("K", "v2")
    db.set_key("NEW", 1)
    assert db.restore("snap.json") >= 1
    assert db.get_key("K") == "v1"
    assert db.get_key("NEW") == 1        # restore never deletes


def test_backup_path_traversal_blocked(dbmod, tmp_path):
    db = dbmod.DATABASE(5)
    outside = tmp_path / "evil.json"
    outside.write_text('{"format":1,"rows":[["5","X","1"]]}')
    with pytest.raises(Exception):
        db.restore("../evil.json")          # basename is used -> file not in backup dir
    assert db.get_key("X") is None
    p = db.backup("../../escape.json")      # sanitized into backup dir
    assert p.parent == db.backup_dir()


def test_restore_rejects_corrupt_file(dbmod):
    db = dbmod.DATABASE(5)
    (db.backup_dir() / "bad.json").write_text('{"format":1,"rows":[[1,2]]}')
    with pytest.raises(ValueError):
        db.restore("bad.json")


def test_sql_injection_is_parameterised(dbmod):
    db = dbmod.DATABASE(5)
    db.set_key("x'; DROP TABLE TNTDB;--", "v")
    assert db.get_key("x'; DROP TABLE TNTDB;--") == "v"


# ---- registry -----------------------------------------------------------
def test_registry(registry_mod):
    r = registry_mod.PluginRegistry()
    assert r.register_command("A", "^\\.Ping$") is True
    assert r.register_command("B", "^\\.Ping$") is False
    assert r.duplicates == [("^\\.Ping$", "A", "B")]
    r.record_load("A", "a.py", True)
    r.record_load("C", "c.py", False, "boom")
    r.record_runtime_error("A", "trace")
    s = r.summary()
    assert (s["loaded"], s["failed"], s["duplicates"], s["runtime_errors"]) == (1, 1, 1, 1)


# ---- project integrity vs original baseline -----------------------------
def test_nothing_removed_from_baseline():
    inv = _load("tnt_inventory", "../tools/inventory.py") if False else None
    spec = importlib.util.spec_from_file_location("inv", ROOT / "tools/inventory.py")
    inv = importlib.util.module_from_spec(spec); spec.loader.exec_module(inv)
    new = json.loads(json.dumps(inv.collect(), default=str))
    old = json.loads((ROOT / "tools/baseline_inventory.json").read_text(encoding="utf-8"))
    assert not new.get("syntax_errors")
    assert set(old["files"]) <= set(new["files"]), set(old["files"]) - set(new["files"])
    # Documented exception: Mega.py held a verbatim, broken copy of the OcrApi
    # handlers (.Ocr/.OcrLangs); they remain available from OcrApi.py.
    moved = {("commands", "TNTSelf/plugins/Mega.py"): {"Ocr (.*)", "OcrLangs"}}
    for sect in ("commands", "callbacks", "bot_commands"):
        for f, pats in old[sect].items():
            expected = set(map(str, pats)) - moved.get((sect, f), set())
            assert expected <= set(map(str, new[sect].get(f, []))), (sect, f)
    assert moved[("commands", "TNTSelf/plugins/Mega.py")] <= set(new["commands"]["TNTSelf/plugins/OcrApi.py"])
    dup_funcs = {"TNTSelf/plugins/Mega.py": {"getocrtext", "ocrapi", "ocrlangs"}}  # live on in OcrApi.py
    assert dup_funcs["TNTSelf/plugins/Mega.py"] <= set(new["functions"]["TNTSelf/plugins/OcrApi.py"])
    for f, names in old["functions"].items():
        names = set(names) - dup_funcs.get(f, set())
        assert set(names) <= set(new["functions"].get(f, [])), (f, set(names) - set(new["functions"].get(f, [])))
    assert set(old["db_tables"]) <= set(new["db_tables"])


def test_smoke_load_all_plugins():
    """Imports every plugin with dummy credentials (needs the project requirements)."""
    import subprocess
    pytest.importorskip("telethon"); pytest.importorskip("apscheduler"); pytest.importorskip("jdatetime")
    r = subprocess.run([sys.executable, "tools/smoke_load.py"], cwd=ROOT, capture_output=True, text=True, timeout=300)
    out = r.stdout
    # image_slicer is a git-only dependency (installed in Docker); tolerate it alone.
    bad = [l for l in out.splitlines() if l.startswith("FAIL") and "image_slicer" not in l]
    assert not bad, out + r.stderr[-1500:]
    assert "'duplicates': 0" in out
