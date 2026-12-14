"""Offline tests for the Kurigram migration layer (sessions, buttons, conversations)."""
import asyncio
import os
import struct
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("pyrogram")
import importlib.util

PKG = Path(__file__).resolve().parent.parent / "TNTSelf"


def _load(name):
    """Load a standalone module without importing the TNTSelf package (needs env vars)."""
    spec = importlib.util.spec_from_file_location(f"kur_{name}", PKG / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


sessions = _load("sessions")
compat = _load("compat")
conversation = _load("conversation")

KEY = bytes(range(256))


def _telethon_string(dc=2, ip="149.154.167.51", port=443):
    telethon = pytest.importorskip("telethon")
    from telethon.sessions import StringSession
    from telethon.crypto import AuthKey
    session = StringSession()
    session.set_dc(dc, ip, port)
    session.auth_key = AuthKey(KEY)
    return session.save()


def test_telethon_to_pyrogram_roundtrip():
    value = _telethon_string()
    converted = sessions.to_pyrogram(value, 12345, is_bot=False)
    parsed = sessions.parse_pyrogram(converted)
    assert parsed == (2, 12345, False, KEY, 0, False)
    assert sessions.is_valid(value) and sessions.is_valid(converted)


def test_converted_string_is_understood_by_kurigram():
    from pyrogram.storage import Storage
    converted = sessions.to_pyrogram(_telethon_string(dc=4), 777, is_bot=True)
    assert struct.calcsize(Storage.SESSION_STRING_FORMAT) == sessions.PYROGRAM_SIZE
    dc, api, test, key, uid, bot = struct.unpack(
        Storage.SESSION_STRING_FORMAT, sessions._b64decode(converted))
    assert (dc, api, test, key, uid, bot) == (4, 777, False, KEY, 0, True)


def test_pyrogram_string_passthrough_and_garbage():
    own = sessions.build_pyrogram(2, 1, KEY, 42)
    assert sessions.to_pyrogram(own, 1) == own
    assert not sessions.is_valid("not-a-session")
    with pytest.raises(Exception):
        sessions.to_pyrogram("garbage", 1)


def test_buttons_and_markup():
    from pyrogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove
    Button, markup = compat.Button, compat.markup
    inline = markup([[Button.inline("a", data="x"), Button.url("u", "https://t.me")], [Button.inline("b")]])
    assert isinstance(inline, InlineKeyboardMarkup)
    assert inline.inline_keyboard[0][0].callback_data == "x"
    assert inline.inline_keyboard[1][0].callback_data == "b"
    assert isinstance(markup([[Button.request_phone("share")]]), ReplyKeyboardMarkup)
    assert isinstance(markup(Button.clear()), ReplyKeyboardRemove)
    assert markup(None) is None and markup([]) is None
    with pytest.raises(ValueError):
        Button.inline("big", data="x" * 65)


def test_conversation_ask_receives_reply():
    sent = []

    class App:
        async def send_message(self, chat_id, text, **kw):
            sent.append(text)

    async def scenario():
        app = App()
        task = asyncio.ensure_future(conversation.ask(app, 5, "name?", timeout=2))
        await asyncio.sleep(0.05)
        assert conversation.waiting(5, 5)
        with pytest.raises(conversation.AlreadyWaiting):
            await conversation.ask(app, 5, timeout=1)
        message = SimpleNamespace(chat=SimpleNamespace(id=5), from_user=SimpleNamespace(id=5),
                                  stop_propagation=lambda: sent.append("stopped"))
        await conversation._collector(app, message)
        assert await task is message
        assert not conversation.waiting(5, 5)
        with pytest.raises(asyncio.TimeoutError):
            await conversation.ask(app, 5, timeout=0.05)
        assert not conversation.waiting(5, 5)

    asyncio.new_event_loop().run_until_complete(scenario())
    assert sent[0] == "name?" and "stopped" in sent


def test_message_sugar_installed():
    from pyrogram.types import CallbackQuery, Message
    for name in ("chat_id", "sender_id", "raw_text", "reply_message", "is_private", "edit", "respond", "reply"):
        assert hasattr(Message, name), name
    for name in ("data_match", "sender_id", "edit", "respond"):
        assert hasattr(CallbackQuery, name), name
