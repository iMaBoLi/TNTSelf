"""One theme for every text the bot sends to Telegram.

All messages, edits, captions and inline results pass through the Kurigram methods
wrapped here: the first line gets the theme symbol and is made bold, no matter
which plugin or helper built it. Text that belongs to the user (their own
messages, saved replies, copies) must not change: wrap it in ``Raw`` or send it
inside ``with untouched():``.
"""
from __future__ import annotations

import functools
import inspect
import re
from contextlib import contextmanager
from contextvars import ContextVar

from pyrogram import Client, enums
from pyrogram.types import InputTextMessageContent, Message

SYMBOL = "֍"
_MARKS = (SYMBOL, "🚆")  # Railway messages keep their own mark
_SKIP_START = ("/", ".", "@", "http://", "https://", "tg://", ">", "```", "<pre", "<blockquote")
_HTML_TAG = re.compile(r"<(/?)(b|strong|i|em|u|s|a|code|spoiler|tg-spoiler|tg-emoji|emoji)\b[^<>]*>")
# Same convention as the plugins: the theme symbol replaces a leading emoji.
_EMOJI = "[\U0001F000-\U0001FAFF\u2139\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF]"
_LEADING_EMOJI = re.compile(f"^(?:{_EMOJI}[\uFE0F\u200D]*)+ *")
_off: ContextVar[bool] = ContextVar("tnt_theme_off", default=False)


class Raw(str):
    """A string that is sent exactly as it is."""


@contextmanager
def untouched():
    token = _off.set(True)
    try:
        yield
    finally:
        _off.reset(token)


def _balanced(line):
    stack = []
    for closing, name in _HTML_TAG.findall(line):
        if not closing:
            stack.append(name)
        elif not stack or stack.pop() != name:
            return False
    return not stack


def _drop_emoji(head):
    """Drop a decorative leading emoji; keep it when the line has more (boards, card hands)."""
    rest = _LEADING_EMOJI.sub("", head)
    return head if re.search(_EMOJI, rest) else rest


def style(text, mode=None):
    """Return ``text`` with a themed first line (``mode`` is the Kurigram parse mode)."""
    if (not isinstance(text, str) or isinstance(text, Raw) or _off.get()
            or mode == enums.ParseMode.DISABLED):
        return text
    body = text.lstrip("\n")
    head, sep, tail = body.partition("\n")
    lead = text[:len(text) - len(body)]
    if head.lstrip().startswith(_SKIP_START) or not any(c.isalpha() for c in _HTML_TAG.sub("", head)):
        return text

    html = mode == enums.ParseMode.HTML or (mode == enums.ParseMode.DEFAULT and "<b>" in head)
    opener = "<b>" if html else "**"
    marked = any(mark in head for mark in _MARKS)
    # 2 extra characters must not push a full message over Telegram's limit.
    room = len(text) <= 4090

    if opener in head:
        if marked or not room:
            return text
        if head.startswith(opener):
            head = f"{opener}{SYMBOL} {_drop_emoji(head[len(opener):])}"
        else:
            head = f"{SYMBOL} {_drop_emoji(head)}"
    else:
        if html and not _balanced(head):
            return text
        if not html and head.count("`") % 2:
            return text
        if not marked and room:
            head = f"{SYMBOL} {_drop_emoji(head)}"
        head = f"<b>{head}</b>" if html else f"**{head}**"
    return f"{lead}{head}{sep}{tail}"


def _wrap(owner, name, text_arg, entities_arg, normalize):
    original = getattr(owner, name, None)
    if original is None:
        return
    signature = inspect.signature(original)

    @functools.wraps(original)
    async def method(*args, **kwargs):
        bound = signature.bind(*args, **kwargs)
        values = bound.arguments
        mode = normalize(values.get("parse_mode"))
        if mode is not None:
            values["parse_mode"] = mode
        text = values.get(text_arg)
        # Explicit entities point at fixed offsets, so such text is never changed.
        if text and not values.get(entities_arg):
            client = values.get("self")
            values[text_arg] = style(text, mode if mode is not None else getattr(client, "parse_mode", None))
        return await original(*bound.args, **bound.kwargs)

    setattr(owner, name, method)


def _copying(owner, name):
    original = getattr(owner, name, None)
    if original is None:
        return

    @functools.wraps(original)
    async def method(*args, **kwargs):
        with untouched():
            return await original(*args, **kwargs)

    setattr(owner, name, method)


def install(normalize):
    """Wrap the outgoing Kurigram methods; ``normalize`` turns "html"/"md" into a ParseMode."""
    for name in ("send_message", "edit_message_text", "edit_inline_text"):
        _wrap(Client, name, "text", "entities", normalize)
    for name in ("edit_message_caption", "send_cached_media", "send_photo", "send_video",
                 "send_audio", "send_document", "send_animation", "send_voice"):
        _wrap(Client, name, "caption", "caption_entities", normalize)
    for owner, name in ((Client, "copy_message"), (Client, "copy_media_group"), (Message, "copy")):
        _copying(owner, name)

    original_init = InputTextMessageContent.__init__

    @functools.wraps(original_init)
    def init(self, message_text, parse_mode=None, *args, **kwargs):
        mode = normalize(parse_mode)
        entities = args[0] if args else kwargs.get("entities")
        if not entities:
            # Without a mode the bot client's default (Markdown only) applies.
            message_text = style(message_text, mode or enums.ParseMode.MARKDOWN)
        original_init(self, message_text, mode, *args, **kwargs)

    InputTextMessageContent.__init__ = init
