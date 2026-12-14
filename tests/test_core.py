"""Offline tests: no Telegram credentials or network are needed."""
import ast
import importlib.util
import json
import re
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


# ---- language ------------------------------------------------------------
def test_no_persian_ui_or_language_layer_left():
    persian = re.compile("[\u0600-\u06FF]")
    # Persian text that is functional data (number-to-word, digit fonts, word filters)
    # lives in these files and is intentionally kept.
    data_files = {"NumberToWord.py", "data.py", "utils.py"}
    offenders = [
        str(path.relative_to(ROOT)) for path in PKG.rglob("*.py")
        if path.name not in data_files and persian.search(path.read_text(encoding="utf-8"))
    ]
    assert offenders == []
    assert not (PKG / "locales").exists() and not (PKG / "locals").exists()
    assert not (PKG / "functions/i18n.py").exists()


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
    # Documented exception: these plugins were merged into a successor and their
    # files removed on purpose. Every old command must still be matched by a
    # command pattern registered in the successor.
    merged = {
        "TNTSelf/plugins/InstagramFilter.py": ("TNTSelf/plugins/PhotoLab.py", ["SFclarendon", "SF1977"]),
        "TNTSelf/plugins/FilterPhoto.py": ("TNTSelf/plugins/PhotoLab.py", ["SPBw", "SPBlur", "SPContour", "SPDetail", "SPEmboss", "SPEdge", "SPSmooth", "SPSharpen"]),
        "TNTSelf/plugins/GoldPrice.py": ("TNTSelf/plugins/MarketPrices.py", ["SGold"]),
        "TNTSelf/plugins/CoinPrice.py": ("TNTSelf/plugins/MarketPrices.py", ["SCoin"]),
        "TNTSelf/plugins/CryptoPrice.py": ("TNTSelf/plugins/MarketPrices.py", ["SCrypto", "SCrypto btc"]),
        "TNTSelf/plugins/CurrencyPrice.py": ("TNTSelf/plugins/MarketPrices.py", ["SCurrency", "SOCurrency"]),
    }
    # Rewritten in place with table-driven patterns (checked via the table keys).
    rewritten = {"TNTSelf/plugins/FilterVideo.py": ["SVBw", "SVNegative", "SVBlur", "SVInvert", "SVContrast", "SVGray", "SVMirror"]}
    merged = {**merged, **{k: (k, v) for k, v in rewritten.items()}}
    # Documented exception: the Persian/language layer was removed on purpose
    # (English only; plugin texts live inside each plugin).
    language_layer = {"TNTSelf/functions/i18n.py"}
    # The manager-bot user management moved into the new admin console (bot/Admin.py).
    language_layer |= {"TNTSelf/bot/Users.py", "TNTSelf/functions/fasttelethon.py"}
    old["files"] = [f for f in old["files"] if f not in language_layer]
    for section in old.values():
        if isinstance(section, dict):
            for f in language_layer:
                section.pop(f, None)
    assert set(old["files"]) - {k for k in merged if k not in rewritten} <= set(new["files"]), set(old["files"]) - set(merged) - set(new["files"])
    for old_file, (target, samples) in merged.items():
        assert target in new["files"]
        patterns = [re.compile("(?i)^" + str(p) + "$") for p in new["commands"].get(target, []) if p]
        source = (ROOT / target).read_text(encoding="utf-8")
        for sample in samples:
            # Photo Lab builds its SP/SF patterns from the FILTERS tables at import
            # time, so those are checked against the table keys in the source.
            key = sample[2:].lower()
            assert any(p.match(sample) for p in patterns) or (sample[:2] in ("SP", "SF", "SV") and f'"{key}"' in source.lower()), (old_file, sample)
    # Documented exception: Mega.py held a verbatim, broken copy of the OcrApi
    # handlers (.Ocr/.OcrLangs); they remain available from OcrApi.py.
    moved = {("commands", "TNTSelf/plugins/Mega.py"): {"Ocr (.*)", "OcrLangs"},
             # Language selection was removed together with Persian support.
             ("callbacks", "TNTSelf/bot/Settings.py"): {"SetLanguage:(bot|self):(\\d+)", "SetLanguageValue:(bot|self):(\\d+):(en|fa)"},
             # STorob now requires a non-empty query ((.+) instead of (.*)).
             ("commands", "TNTSelf/plugins/Torob.py"): {"STorob (.*)"}}
    assert "STorob (.+)" in new["commands"]["TNTSelf/plugins/Torob.py"]
    # Plugins whose inline UI was intentionally rewritten: their internal callback
    # payloads and helper functions changed, but every user-facing command is still
    # checked below.
    ui_rewritten = {"TNTSelf/plugins/Football.py", "TNTSelf/plugins/MainHelp.py", "TNTSelf/plugins/MainManage.py",
                    "TNTSelf/plugins/MainPanel.py", "TNTSelf/plugins/ImageSlicer.py",
                    # Manager-bot UI files rewritten for English-only operation.
                    "TNTSelf/bot/Help.py", "TNTSelf/bot/Menus.py", "TNTSelf/bot/Settings.py", "TNTSelf/bot/Panel.py",
                    # Kurigram migration: framework internals were rewritten.
                    "TNTSelf/Clients.py", "TNTSelf/events/Command.py", "TNTSelf/events/BotCommand.py",
                    "TNTSelf/events/Callback.py", "TNTSelf/events/Inline.py", "TNTSelf/functions/helper.py",
                    "TNTSelf/functions/core.py"}
    for sect in ("commands", "callbacks", "bot_commands"):
        for f, pats in old[sect].items():
            if f in merged or (sect != "commands" and f in ui_rewritten):
                continue
            expected = set(map(str, pats)) - moved.get((sect, f), set())
            assert expected <= set(map(str, new[sect].get(f, []))), (sect, f)
    assert moved[("commands", "TNTSelf/plugins/Mega.py")] <= set(new["commands"]["TNTSelf/plugins/OcrApi.py"])
    dup_funcs = {"TNTSelf/plugins/Mega.py": {"getocrtext", "ocrapi", "ocrlangs"}}  # live on in OcrApi.py
    assert dup_funcs["TNTSelf/plugins/Mega.py"] <= set(new["functions"]["TNTSelf/plugins/OcrApi.py"])
    for f, names in old["functions"].items():
        if f in merged or f in ui_rewritten:
            continue
        names = set(names) - dup_funcs.get(f, set())
        assert set(names) <= set(new["functions"].get(f, [])), (f, set(names) - set(new["functions"].get(f, [])))
    assert set(old["db_tables"]) <= set(new["db_tables"])


def test_smoke_load_all_plugins():
    """Imports every plugin with dummy credentials (needs the project requirements)."""
    import subprocess
    pytest.importorskip("pyrogram"); pytest.importorskip("apscheduler"); pytest.importorskip("jdatetime")
    r = subprocess.run([sys.executable, "tools/smoke_load.py"], cwd=ROOT, capture_output=True, text=True, timeout=300)
    out = r.stdout
    # image_slicer is a git-only dependency (installed in Docker); tolerate it alone.
    bad = [l for l in out.splitlines() if l.startswith("FAIL") and "image_slicer" not in l]
    assert not bad, out + r.stderr[-1500:]
    assert "'duplicates': 0" in out
