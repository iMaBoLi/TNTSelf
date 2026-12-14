"""Offline smoke test of the admin console: every route runs against a fake Telegram layer."""
import asyncio
import importlib.util
import os
import re
import sys
import types
from pathlib import Path

import pytest

pytest.importorskip("pyrogram")

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "TNTSelf"


class FakeEvent:
    def __init__(self, data, sender=1, private=True):
        self.data_match = None
        self.sender_id = sender
        self.chat_id = sender
        self.is_private = private
        self.out = []
        self.client = None

    async def edit(self, text=None, buttons=None):
        self.out.append(("edit", text, buttons))
        return self

    async def respond(self, text=None, **kw):
        self.out.append(("respond", text, kw.get("buttons")))
        return self

    async def answer(self, *a, **k):
        self.out.append(("answer", a, k))


@pytest.fixture()
def admin(tmp_path, monkeypatch):
    for k in ("DATABASE_URL", "RAILWAY_PROJECT_ID", "RAILWAY_ENVIRONMENT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("SQLITE_PATH", str(tmp_path / "t.db"))
    monkeypatch.setenv("BACKUP_DIR", str(tmp_path / "bk"))
    monkeypatch.setenv("MAINPATH", str(tmp_path / "dl"))

    saved = {k: v for k, v in sys.modules.items() if k == "TNTSelf" or k.startswith("TNTSelf.")}
    for k in saved:
        del sys.modules[k]
    pkg = types.ModuleType("TNTSelf")
    pkg.__path__ = [str(PKG)]
    sys.modules["TNTSelf"] = pkg

    def load(name, rel):
        spec = importlib.util.spec_from_file_location(name, PKG / rel)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod

    config = load("TNTSelf.config", "config.py")
    pkg.config = config
    dbmod = load("TNTSelf.functions.database", "functions/database.py")
    sys.modules["TNTSelf.functions"] = types.ModuleType("TNTSelf.functions")
    sys.modules["TNTSelf.functions"].__path__ = [str(PKG / "functions")]
    sys.modules["TNTSelf.functions"].DATABASE = dbmod.DATABASE
    registry = load("TNTSelf.functions.registry", "functions/registry.py")

    handlers = {}
    client = types.SimpleNamespace(
        DB=dbmod.DATABASE(0), ADMINS=config.ADMINS, clients={}, COMMANDS={"x": {"command": "x", "count": 3, "last": 0}},
        PLUGINS=[], START_TIME=0, __version__="t", _extra_clients=[], LOGS=__import__("logging").getLogger("t"),
        functions=types.SimpleNamespace(mention=lambda e: "u"), STRINGS={},
        scheduler=types.SimpleNamespace(get_jobs=lambda: [], running=False),
        bot=types.SimpleNamespace(PLUGINS=[]),
    )
    client.Callback = lambda **kw: (lambda f: handlers.setdefault(f.__name__, f) or f)
    client.BotCommand = lambda **kw: (lambda f: handlers.setdefault(f.__name__, f) or f)
    client.getstrings = lambda s: s
    pkg.client = client
    for name, rel in (("sessions", "sessions.py"), ("compat", "compat.py"),
                      ("conversation", "conversation.py"), ("Clients", "Clients.py")):
        setattr(pkg, name, load(f"TNTSelf.{name}", rel))
    load("TNTSelf.bot", "bot/__init__.py")
    sys.modules["TNTSelf.bot"].__path__ = [str(PKG / "bot")]
    load("TNTSelf.bot.common", "bot/common.py")
    load("TNTSelf.bot.Menus", "bot/Menus.py")
    load("TNTSelf.bot.Uninstall", "bot/Uninstall.py")
    mod = load("TNTSelf.bot.Admin", "bot/Admin.py")
    yield mod, client
    for k in [k for k in sys.modules if k == "TNTSelf" or k.startswith("TNTSelf.")]:
        del sys.modules[k]
    sys.modules.update(saved)


def run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


def call(mod, route):
    event = FakeEvent(route)
    payload = route

    class Match:
        @staticmethod
        def group(_index):
            return payload

    event.data_match = Match()
    run(mod.admin_router(event))
    return event


ROUTES = [
    "home", "stats", "ul:all:0", "ul:run:0", "ul:ban:0", "ul:exp:0", "ulx:all", "ud:555000111",
    "k:555000111:0:m", "k:555000111:0:a", "k:0:0:a", "bc", "bulk", "bg", "set", "set:maint", "set:reg", "adm",
    "ch", "db", "db:ls:0", "db:exp", "db:expfull", "sys", "sys:logs", "sys:plugins", "sys:jobs", "sys:disk",
    "sys:sessions", "cmd:0", "cmd:0:reset", "aud:0", "ua:555000111:zero", "ua:555000111:unban",
    "ua:555000111:sdb", "ua:555000111:resetok", "bstop", "brst", "bunv",
]


@pytest.mark.parametrize("route", ROUTES)
def test_route_renders(admin, route):
    mod, client = admin
    client.DB.set_key(555000111, {"Phone": "+1", "PhoneVerified": True, "Expires": 90, "Runned": False})
    client.DB.set_key("BOTSESSION", "secret")
    client.DB.set_key("QUICK_MODE", "ON")
    event = call(mod, route)
    assert event.out, route
    for kind, text, _ in event.out:
        if kind == "edit":
            assert len(text) <= 4096


def test_settings_ban_and_block(admin):
    mod, client = admin
    common = sys.modules["TNTSelf.bot.common"]
    call(mod, "set:maint")
    assert common.bot_settings()["maintenance"] is True
    assert common.access_block_reason(42)
    assert common.access_block_reason(client.ADMINS[0]) is None
    common.set_banned(42, "spam")
    assert "banned" in common.access_block_reason(42).lower()
    common.set_banned(42, None)
    client.DB.set_key(7, {"Phone": "+1", "Expires": 5})
    assert 7 in [u for u, _ in common.all_users()]
    assert mod._audience("act") == [7]


def test_toggle_mode(admin):
    mod, client = admin
    client.DB.set_key("QUICK_MODE", "ON")
    idx = sorted(client.DB.cache).index("QUICK_MODE")
    call(mod, f"kt:0:{idx}:0:m")
    assert client.DB.get_key("QUICK_MODE") == "OFF"
