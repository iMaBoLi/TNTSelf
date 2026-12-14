"""Convenience layer on top of Kurigram (pyrogram).

It keeps handler code short: ``message.edit(...)``, ``message.respond(...)``,
``Button.inline(...)`` with plain row lists, ``query.data_match`` etc. All of it
is implemented with native Kurigram calls; nothing here talks to Telegram on its
own. This module has no dependency on the TNTSelf client so it can be imported
first.
"""
from __future__ import annotations

import io
import mimetypes
import os
from typing import Any

from pyrogram import Client, enums
from pyrogram.types import (
    CallbackQuery, ForceReply, InlineKeyboardButton, InlineKeyboardMarkup, InlineQuery,
    KeyboardButton, LinkPreviewOptions, Message, ReplyKeyboardMarkup, ReplyKeyboardRemove,
)

_MARKUPS = (InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove, ForceReply)


class Button:
    """Small factory producing Kurigram buttons."""

    @staticmethod
    def inline(text, data=None, **_ignored):
        if data is None:
            data = text
        if isinstance(data, (bytes, bytearray, memoryview)):
            data = bytes(data).decode("utf-8", "replace")
        data = str(data)
        if len(data.encode("utf-8")) > 64:
            raise ValueError("Callback data cannot exceed Telegram's 64-byte limit")
        return InlineKeyboardButton(str(text), callback_data=data)

    @staticmethod
    def url(text, url, **_ignored):
        return InlineKeyboardButton(str(text), url=url)

    @staticmethod
    def request_phone(text, **_ignored):
        return KeyboardButton(str(text), request_contact=True)

    @staticmethod
    def text(text, **_ignored):
        return KeyboardButton(str(text))

    @staticmethod
    def clear():
        return ReplyKeyboardRemove()


def markup(buttons: Any):
    """Turn rows of buttons (or an existing markup) into a Kurigram reply markup."""
    if buttons is None or isinstance(buttons, _MARKUPS):
        return buttons
    if isinstance(buttons, (InlineKeyboardButton, KeyboardButton)):
        buttons = [[buttons]]
    rows = []
    for row in buttons:
        rows.append(list(row) if isinstance(row, (list, tuple)) else [row])
    rows = [row for row in rows if row]
    if not rows:
        return None
    if any(isinstance(item, KeyboardButton) for row in rows for item in row):
        return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=True)
    return InlineKeyboardMarkup(rows)


def _parse_mode(value, default=None):
    if value is None:
        return default
    if value is False or value == "":
        return enums.ParseMode.DISABLED
    return value


def _preview(link_preview):
    if link_preview is None:
        return None
    return LinkPreviewOptions(is_disabled=not link_preview)


_PHOTO = {".jpg", ".jpeg", ".png", ".webp"}
_VIDEO = {".mp4", ".mkv", ".mov", ".webm", ".avi"}
_AUDIO = {".mp3", ".m4a", ".ogg", ".flac", ".wav", ".opus"}


def _file_kind(file, force_document=False):
    if force_document:
        return "document"
    name = getattr(file, "name", None) if not isinstance(file, (str, os.PathLike)) else str(file)
    ext = os.path.splitext(str(name or ""))[1].lower()
    if ext in _PHOTO and ext != ".webp":
        return "photo"
    if ext in _VIDEO:
        return "video"
    if ext in _AUDIO:
        return "audio"
    return "document"


async def send_file(app: Client, chat_id, file, caption=None, buttons=None, force_document=False,
                    reply_to=None, parse_mode=None, progress=None, **extra):
    kind = _file_kind(file, force_document)
    kwargs = dict(caption=caption or "", reply_markup=markup(buttons), parse_mode=_parse_mode(parse_mode))
    if kwargs["parse_mode"] is None:
        del kwargs["parse_mode"]
    if reply_to:
        kwargs["reply_to_message_id"] = reply_to
    if progress:
        kwargs["progress"] = progress
    kwargs.update(extra)
    sender = {"photo": app.send_photo, "video": app.send_video, "audio": app.send_audio}.get(kind)
    if sender:
        return await sender(chat_id, file, **kwargs)
    return await app.send_document(chat_id, file, force_document=True, **kwargs)


async def get_entity(app: Client, ident):
    """Resolve a user, chat or channel (id or username) to a Kurigram object."""
    if isinstance(ident, str) and ident.lstrip("-").isdigit():
        ident = int(ident)
    if isinstance(ident, int) and ident > 0:
        return await app.get_users(ident)
    if isinstance(ident, str) and not ident.startswith("-"):
        try:
            return await app.get_users(ident)
        except Exception:
            pass
    return await app.get_chat(ident)


async def _send(app: Client, chat_id, text=None, buttons=None, file=None, parse_mode=None,
                link_preview=None, reply_to=None, **extra):
    if file is not None:
        return await send_file(app, chat_id, file, caption=text, buttons=buttons, reply_to=reply_to,
                               parse_mode=parse_mode, **extra)
    kwargs = dict(reply_markup=markup(buttons))
    mode = _parse_mode(parse_mode)
    if mode is not None:
        kwargs["parse_mode"] = mode
    preview = _preview(link_preview)
    if preview is not None:
        kwargs["link_preview_options"] = preview
    if reply_to:
        kwargs["reply_to_message_id"] = reply_to
    kwargs.update(extra)
    return await app.send_message(chat_id, text or "", **kwargs)


# ------------------------------------------------------------------ Message
def _msg_chat_id(self):
    return self.chat.id if self.chat else None


def _msg_sender_id(self):
    if self.from_user:
        return self.from_user.id
    if self.sender_chat:
        return self.sender_chat.id
    return None


async def _msg_edit(self, text=None, buttons=None, file=None, parse_mode=None, link_preview=None, **extra):
    kwargs = dict(reply_markup=markup(buttons))
    mode = _parse_mode(parse_mode)
    if mode is not None:
        kwargs["parse_mode"] = mode
    if file is not None:
        raise NotImplementedError("Editing media is not supported through message.edit()")
    if text is None:
        return await self._client.edit_message_reply_markup(self.chat.id, self.id, kwargs["reply_markup"])
    if self.media and not self.web_page:
        return await self.edit_caption(text, **kwargs)
    preview = _preview(link_preview)
    if preview is not None:
        kwargs["link_preview_options"] = preview
    kwargs.update(extra)
    return await self.edit_text(text, **kwargs)


async def _msg_respond(self, text=None, **kwargs):
    return await _send(self._client, self.chat.id, text, **kwargs)


async def _msg_reply(self, text=None, **kwargs):
    kwargs.setdefault("reply_to", self.id)
    return await _send(self._client, self.chat.id, text, **kwargs)


def _install_message():
    props = {
        "chat_id": property(_msg_chat_id),
        "sender_id": property(_msg_sender_id),
        "raw_text": property(lambda self: self.text or self.caption or ""),
        "client": property(lambda self: self._client),
        "is_reply": property(lambda self: bool(self.reply_to_message_id)),
        "reply_message": property(lambda self: self.reply_to_message),
        "out": property(lambda self: bool(self.outgoing)),
        "is_private": property(lambda self: bool(self.chat and self.chat.type == enums.ChatType.PRIVATE)),
        "is_group": property(lambda self: bool(self.chat and self.chat.type in (enums.ChatType.GROUP, enums.ChatType.SUPERGROUP))),
        "is_channel": property(lambda self: bool(self.chat and self.chat.type == enums.ChatType.CHANNEL)),
    }
    for name, prop in props.items():
        setattr(Message, name, prop)
    Message.edit = _msg_edit
    Message.respond = _msg_respond
    Message.reply = _msg_reply


# ------------------------------------------------------------ CallbackQuery
async def _cb_edit(self, text=None, buttons=None, parse_mode=None, link_preview=None, **extra):
    kwargs = dict(reply_markup=markup(buttons))
    mode = _parse_mode(parse_mode)
    if mode is not None:
        kwargs["parse_mode"] = mode
    target = {"inline_message_id": self.inline_message_id} if self.inline_message_id else \
        {"chat_id": self.message.chat.id, "message_id": self.message.id}
    app = self._client
    if text is None:
        return await app.edit_message_reply_markup(reply_markup=kwargs["reply_markup"], **target)
    if self.message is not None and self.message.media and not self.message.web_page:
        return await app.edit_message_caption(caption=text, **kwargs, **target)
    preview = _preview(link_preview)
    if preview is not None:
        kwargs["link_preview_options"] = preview
    return await app.edit_message_text(text=text, **kwargs, **target, **extra)


async def _cb_respond(self, text=None, **kwargs):
    chat_id = self.message.chat.id if self.message else self.from_user.id
    return await _send(self._client, chat_id, text, **kwargs)


def _install_callback():
    props = {
        "sender_id": property(lambda self: self.from_user.id if self.from_user else 0),
        "chat_id": property(lambda self: self.message.chat.id if self.message else self.from_user.id),
        "is_private": property(lambda self: bool(self.message and self.message.chat.type == enums.ChatType.PRIVATE)),
        "data_match": property(lambda self: self.matches[0] if getattr(self, "matches", None) else None),
        "client": property(lambda self: self._client),
    }
    for name, prop in props.items():
        setattr(CallbackQuery, name, prop)
    CallbackQuery.edit = _cb_edit
    CallbackQuery.respond = _cb_respond


def _install_inline():
    InlineQuery.client = property(lambda self: self._client)
    InlineQuery.sender_id = property(lambda self: self.from_user.id if self.from_user else 0)


async def _get_sender(self):
    return self.from_user


def _install_client():
    Message.get_sender = _get_sender
    CallbackQuery.get_sender = _get_sender
    Client.send_file = send_file
    Client.get_entity = get_entity


def install():
    _install_message()
    _install_callback()
    _install_inline()
    _install_client()


install()


def memory_file(data, name):
    stream = io.BytesIO(data if isinstance(data, bytes) else str(data).encode("utf-8"))
    stream.name = name
    return stream


__all__ = ["Button", "markup", "send_file", "get_entity", "memory_file", "mimetypes"]
