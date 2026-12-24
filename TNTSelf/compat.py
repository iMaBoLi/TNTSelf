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

from pyrogram import Client, enums, errors
from pyrogram.types import (
    CallbackQuery, ForceReply, InlineKeyboardButton, InlineKeyboardMarkup, InlineQuery,
    KeyboardButton, LinkPreviewOptions, Message, Photo, ReplyKeyboardMarkup, ReplyKeyboardRemove,
)

from TNTSelf import theme

_MARKUPS = (InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove, ForceReply)


_DANGER = ("close", "cancel", "resign", "delete", "del", "remove", "stop", "reset", "decline", "quit", "clear", "pause")
_SUCCESS = ("apply", "save", "add", "accept", "confirm", "join", "start", "yes", "export", "draw", "roll", "hold", "go")
_PLAIN = ("empty", "mineopen", "memflip", "selectchess", "promochess")


def _auto_style(data):
    """Pick a native Telegram button color from the callback data."""
    low = str(data).lower()
    if any(low.startswith(x) or f":{x}" in low[:24] for x in _PLAIN):
        return None
    head = low.split(":", 2)
    if head[0] == "tp" and len(head) > 2:
        head = head[2:]
    word = head[0]
    if any(word.startswith(x) for x in _DANGER):
        return "danger"
    if word in ("help", "usershelp", "backbotmenu", "back", "lists") or low.endswith(":0") and ":page:" in low:
        return "success"
    if any(word.startswith(x) for x in _SUCCESS):
        return "success"
    return "primary"


def _style_kwargs(style, data):
    """Native colored buttons (Bot API 9.4); silently skipped on older Kurigram."""
    if style is None:
        style = _auto_style(data)
    if not style or style == "default":
        return {}
    try:
        return {"style": getattr(enums.ButtonStyle, str(style).upper())}
    except AttributeError:
        return {}


class Button:
    """Small factory producing Kurigram buttons."""

    @staticmethod
    def inline(text, data=None, style=None, **_ignored):
        if data is None:
            data = text
        if isinstance(data, (bytes, bytearray, memoryview)):
            data = bytes(data).decode("utf-8", "replace")
        data = str(data)
        if len(data.encode("utf-8")) > 64:
            raise ValueError("Callback Data Cannot Exceed Telegram's 64-byte Limit")
        return InlineKeyboardButton(str(text), callback_data=data, **_style_kwargs(style, data))

    @staticmethod
    def url(text, url, style="primary", **_ignored):
        return InlineKeyboardButton(str(text), url=url, **_style_kwargs(style, ""))

    @staticmethod
    def switch_inline(text, query="", same_peer=False, style="primary", **_ignored):
        extra = _style_kwargs(style, "")
        if same_peer:
            return InlineKeyboardButton(str(text), switch_inline_query_current_chat=query, **extra)
        return InlineKeyboardButton(str(text), switch_inline_query=query, **extra)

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
    if isinstance(value, str):
        mode = {"html": enums.ParseMode.HTML, "md": enums.ParseMode.MARKDOWN,
                "markdown": enums.ParseMode.MARKDOWN}.get(value.lower())
        if mode is not None:
            return mode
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


def _media_file_id(obj):
    """file_id of a Message with media (or of a Kurigram media object)."""
    if isinstance(obj, Message):
        if not obj.media:
            return None
        media = getattr(obj, obj.media.value, None)
        return getattr(media, "file_id", None)
    return getattr(obj, "file_id", None)


def _apply_attributes(kwargs, attributes, kind):
    """Translate TNTSelf.tl document attributes into Kurigram keyword arguments."""
    for attr in attributes or ():
        name = type(attr).__name__
        if name == "DocumentAttributeVideo":
            kwargs["duration"] = int(getattr(attr, "duration", 0) or 0)
            kwargs["width"] = int(getattr(attr, "w", 0) or 0)
            if kind == "video_note":
                kwargs["length"] = kwargs["width"] or 384
            kwargs["height"] = int(getattr(attr, "h", 0) or 0)
        elif name == "DocumentAttributeAudio":
            kwargs["duration"] = int(getattr(attr, "duration", 0) or 0)
            if getattr(attr, "title", None):
                kwargs["title"] = attr.title
            if getattr(attr, "performer", None):
                kwargs["performer"] = attr.performer
        elif name == "DocumentAttributeFilename":
            kwargs["file_name"] = attr.file_name


_KIND_KWARGS = {
    "photo": {"caption", "parse_mode", "reply_markup", "reply_to_message_id", "progress"},
    "video": {"caption", "parse_mode", "reply_markup", "reply_to_message_id", "progress", "duration",
              "width", "height", "thumb", "supports_streaming", "file_name"},
    "audio": {"caption", "parse_mode", "reply_markup", "reply_to_message_id", "progress", "duration",
              "performer", "title", "thumb", "file_name"},
    "animation": {"caption", "parse_mode", "reply_markup", "reply_to_message_id", "progress", "duration",
                  "width", "height", "thumb"},
    "voice": {"caption", "parse_mode", "reply_markup", "reply_to_message_id", "progress", "duration"},
    "video_note": {"reply_markup", "reply_to_message_id", "progress", "duration", "thumb", "length"},
    "document": {"caption", "parse_mode", "reply_markup", "reply_to_message_id", "progress", "thumb",
                 "file_name", "force_document"},
}


async def send_file(app: Client, chat_id, file, caption=None, buttons=None, force_document=False,
                    reply_to=None, parse_mode=None, progress=None, progress_callback=None,
                    attributes=None, thumb=None, supports_streaming=None, voice_note=False,
                    video_note=False, **extra):
    """Telethon-style ``send_file``: paths, URLs, streams, messages, file ids and albums."""
    progress = progress or progress_callback or getattr(file, "progress", None)
    animated = False
    if hasattr(file, "emoji") and type(file).__name__ == "InputMediaDice":
        return await app.send_dice(chat_id, file.emoji, reply_to_message_id=reply_to)
    if isinstance(file, (list, tuple)):
        return await _send_album(app, chat_id, list(file), caption, force_document, reply_to)
    cached = False
    if isinstance(file, Message):
        file = _media_file_id(file)
        cached = True
    elif not isinstance(file, (str, os.PathLike, io.IOBase, bytes)) and getattr(file, "file_id", None):
        file = file.file_id
        cached = True
    if (not cached and isinstance(file, str) and not file.startswith(("http://", "https://"))
            and "/" not in file and "." not in file and len(file) > 30 and not os.path.exists(file)):
        cached = True  # looks like a Telegram file_id
    if cached:
        if isinstance(caption, (list, tuple)):
            caption = caption[0] if caption else None
        return await app.send_cached_media(
            chat_id, file, caption=caption or "", reply_markup=markup(buttons),
            reply_to_message_id=reply_to, **({"parse_mode": _parse_mode(parse_mode)} if parse_mode else {}))
    if isinstance(file, os.PathLike):
        file = str(file)
    if isinstance(caption, (list, tuple)):
        caption = caption[0] if caption else None
    if any(type(a).__name__ == "DocumentAttributeAudio" and getattr(a, "voice", None) for a in attributes or ()):
        voice_note = True
    for attr in attributes or ():
        if type(attr).__name__ == "DocumentAttributeAnimated":
            animated = True
        if type(attr).__name__ == "DocumentAttributeVideo" and getattr(attr, "round_message", False):
            video_note = True
    if voice_note:
        kind = "voice"
    elif video_note:
        kind = "video_note"
    elif animated:
        kind = "animation"
    else:
        kind = _file_kind(file, force_document)
    kwargs = dict(caption=caption or "", reply_markup=markup(buttons), parse_mode=_parse_mode(parse_mode),
                  progress=progress, thumb=thumb, supports_streaming=supports_streaming)
    kwargs["reply_to_message_id"] = reply_to
    _apply_attributes(kwargs, attributes, kind)
    kwargs.update(extra)
    allowed = _KIND_KWARGS[kind]
    kwargs = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
    if kind == "document":
        kwargs["force_document"] = True
    sender = {"photo": app.send_photo, "video": app.send_video, "audio": app.send_audio,
              "voice": app.send_voice, "video_note": app.send_video_note,
              "animation": app.send_animation}.get(kind)
    if sender:
        return await sender(chat_id, file, **kwargs)
    return await app.send_document(chat_id, file, **kwargs)


async def _send_album(app, chat_id, files, caption, force_document, reply_to):
    from pyrogram.types import InputMediaDocument, InputMediaPhoto, InputMediaVideo
    captions = caption if isinstance(caption, (list, tuple)) else None
    sent = []
    for start in range(0, len(files), 10):
        group = []
        for index, item in enumerate(files[start:start + 10]):
            if isinstance(item, Message):
                item = _media_file_id(item)
            elif not isinstance(item, (str, os.PathLike, io.IOBase, bytes)) and getattr(item, "file_id", None):
                item = item.file_id
            elif isinstance(item, os.PathLike):
                item = str(item)
            text = captions[start + index] if captions and start + index < len(captions) else None
            if captions is None and caption and start == 0 and index == 0:
                text = caption
            kind = _file_kind(item, force_document)
            cls = {"photo": InputMediaPhoto, "video": InputMediaVideo}.get(kind, InputMediaDocument)
            group.append(cls(item, caption=text or ""))
        if len(group) == 1:
            first = group[0]
            sent.append(await send_file(app, chat_id, first.media, caption=first.caption or None,
                                        force_document=force_document, reply_to=reply_to))
        else:
            sent.extend(await app.send_media_group(chat_id, group, reply_to_message_id=reply_to))
    return sent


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
        raise NotImplementedError("Editing Media Is Not Supported Through message.edit()")
    if text is None:
        return await self._client.edit_message_reply_markup(self.chat.id, self.id, kwargs["reply_markup"])
    try:
        if self.media and not self.web_page:
            return await self.edit_caption(text, **kwargs)
        preview = _preview(link_preview)
        if preview is not None:
            kwargs["link_preview_options"] = preview
        kwargs.update(extra)
        return await self.edit_text(text, **kwargs)
    except errors.MessageNotModified:
        # The message already shows this text, e.g. a second "Please Wait".
        return self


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
        "is_group": property(lambda self: bool(self.chat and self.chat.type in (enums.ChatType.GROUP, enums.ChatType.SUPERGROUP, enums.ChatType.FORUM))),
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
    app = self._client
    inline_id = self.inline_message_id
    target = {"chat_id": self.message.chat.id, "message_id": self.message.id} if not inline_id else {}
    if text is None:
        if inline_id:
            return await app.edit_inline_reply_markup(inline_id, reply_markup=kwargs["reply_markup"])
        return await app.edit_message_reply_markup(reply_markup=kwargs["reply_markup"], **target)
    if self.message is not None and self.message.media and not self.message.web_page:
        return await app.edit_message_caption(caption=text, **kwargs, **target)
    preview = _preview(link_preview)
    if preview is not None:
        kwargs["link_preview_options"] = preview
    if inline_id:
        return await app.edit_inline_text(inline_id, text, **kwargs)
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


# ------------------------------------------------------- Telethon-style extras
class UploadedFile(str):
    """Result of ``client.upload_file``: the path plus the progress callback for the real upload."""

    def __new__(cls, path, progress=None):
        obj = super().__new__(cls, os.fspath(path) if isinstance(path, os.PathLike) else path)
        obj.progress = progress
        return obj


class _Str(str):
    """str that also answers ``.decode()`` (callback data used to be bytes)."""

    def decode(self, *_args, **_kwargs):
        return str(self)


class _Match:
    """Wraps ``re.Match`` so every group is a :class:`_Str`."""

    def __init__(self, match):
        self._match = match

    def _wrap(self, value):
        return _Str(value) if isinstance(value, str) else value

    def group(self, *args):
        result = self._match.group(*args)
        if isinstance(result, tuple):
            return tuple(self._wrap(item) for item in result)
        return self._wrap(result)

    def groups(self, *args, **kwargs):
        return tuple(self._wrap(item) for item in self._match.groups(*args, **kwargs))

    def __getitem__(self, item):
        return self._wrap(self._match[item])

    def __getattr__(self, name):
        return getattr(self._match, name)


class _Builder:
    """``event.builder`` for inline queries."""

    @staticmethod
    def article(title, text=None, buttons=None, description=None, parse_mode=None, link_preview=True, **_ignored):
        from pyrogram.types import InlineQueryResultArticle, InputTextMessageContent
        content_kwargs = {}
        mode = _parse_mode(parse_mode)
        if mode is not None:
            content_kwargs["parse_mode"] = mode
        if link_preview is False:
            content_kwargs["link_preview_options"] = LinkPreviewOptions(is_disabled=True)
        return InlineQueryResultArticle(
            title=title, description=description,
            input_message_content=InputTextMessageContent(text or title, **content_kwargs),
            reply_markup=markup(buttons),
        )

    @staticmethod
    def photo(file, text=None, buttons=None, **_ignored):
        from pyrogram.types import InlineQueryResultPhoto
        return InlineQueryResultPhoto(photo_url=file, caption=text or "", reply_markup=markup(buttons))


class InlineResult:
    """A result of ``client.inline_query`` that can be sent with ``click``."""

    def __init__(self, app, query_id, result):
        self._app, self._query_id, self._result = app, query_id, result
        self.id = result.id
        self.title = getattr(result, "title", None)

    async def click(self, entity, reply_to=None, **_ignored):
        chat_id = entity.id if hasattr(entity, "id") else entity
        return await self._app.send_inline_bot_result(chat_id, self._query_id, self.id,
                                                      reply_to_message_id=reply_to)


async def inline_query(app: Client, bot, query="", **_ignored):
    bot = getattr(bot, "username", bot)
    found = await app.get_inline_bot_results(bot, query)
    return [InlineResult(app, found.query_id, item) for item in found.results]


async def _msg_get_chat(self):
    return self.chat


async def _msg_get_reply(self):
    return self.reply_to_message


async def _msg_download_media(self, file=None, progress_callback=None, **_ignored):
    kwargs = {}
    if file:
        kwargs["file_name"] = str(file)
    if progress_callback:
        kwargs["progress"] = progress_callback
    return await self._client.download_media(self, **kwargs)


class _FileInfo:
    """Subset of Telethon's ``message.file``."""

    def __init__(self, media):
        self._media = media
        self.id = getattr(media, "file_id", None)
        self.size = getattr(media, "file_size", None)
        self.mime_type = getattr(media, "mime_type", None)
        self.name = getattr(media, "file_name", None)
        self.duration = getattr(media, "duration", None)
        self.width = getattr(media, "width", None)
        self.height = getattr(media, "height", None)
        self.title = getattr(media, "title", None)
        self.performer = getattr(media, "performer", None)
        ext = mimetypes.guess_extension(self.mime_type or "") if self.mime_type else None
        if not ext and self.name:
            ext = os.path.splitext(self.name)[1]
        self.ext = ext or (".jpg" if isinstance(media, Photo) else "")


def _msg_file(self):
    if not self.media:
        return None
    media = getattr(self, self.media.value, None)
    return _FileInfo(media) if media is not None else None


def _install_extras():
    Message.get_chat = _msg_get_chat
    Message.get_reply_message = _msg_get_reply
    Message.download_media = _msg_download_media
    Message.sender = property(lambda self: self.from_user or self.sender_chat)
    Message.file = property(_msg_file)
    Message.reply_to_msg_id = property(lambda self: self.reply_to_message_id)
    Message.fwd_from = property(lambda self: self.forward_origin if getattr(self, "forward_origin", None) else None)
    Message.message = property(lambda self: self.text or self.caption or "")
    Message.get_user = _get_sender
    InlineQuery.builder = property(lambda self: _Builder)
    CallbackQuery.data_match = property(
        lambda self: _Match(self.matches[0]) if getattr(self, "matches", None) else None)

    original_cb_answer = CallbackQuery.answer

    async def cb_answer(self, text=None, alert=False, show_alert=None, cache_time=0, url=None):
        return await original_cb_answer(self, text, show_alert=alert if show_alert is None else show_alert,
                                        url=url, cache_time=cache_time)
    CallbackQuery.answer = cb_answer

    original_get_messages = Client.get_messages

    async def get_messages(self, chat_id, message_ids=None, ids=None, limit=None, **kwargs):
        ids = ids if ids is not None else message_ids
        if ids is None and limit:
            return [m async for m in self.get_chat_history(chat_id, limit=limit)]
        if ids is None:
            return await original_get_messages(self, chat_id, **kwargs)
        return await original_get_messages(self, chat_id, ids, **kwargs)
    Client.get_messages = get_messages

    original_download = Client.download_media

    async def download_media(self, message, file=None, file_name=None, progress_callback=None, progress=None, **kwargs):
        target = file_name or (str(file) if file else None)
        if target:
            kwargs["file_name"] = target
        if progress or progress_callback:
            kwargs["progress"] = progress or progress_callback
        try:
            return await original_download(self, message, **kwargs)
        except Exception as exc:
            if "FILE_REFERENCE_EXPIRED" not in str(exc) and type(exc).__name__ != "FileReferenceExpired":
                raise
            chat = getattr(message, "chat", None)
            chat_id = getattr(chat, "id", None) or getattr(message, "chat_id", None)
            message_id = getattr(message, "id", None)
            if chat_id is None or message_id is None:
                raise
            fresh = await original_get_messages(self, chat_id, message_id)
            return await original_download(self, fresh, **kwargs)
    Client.download_media = download_media

    async def iter_messages(self, chat_id, limit=None, search=None, filter=None, from_user=None, reverse=False,
                            offset_id=0, **_ignored):
        limit = limit or 0
        if search is not None or filter is not None or from_user is not None:
            kwargs = {}
            if filter is not None:
                kwargs["filter"] = filter
            if from_user is not None:
                kwargs["from_user"] = from_user
            source = self.search_messages(chat_id, query=search or "", limit=limit, **kwargs)
        else:
            source = self.get_chat_history(chat_id, limit=limit, offset_id=offset_id)
        items = [m async for m in source]
        if reverse:
            items.reverse()
        for item in items:
            yield item
    Client.iter_messages = iter_messages

    async def iter_dialogs(self, limit=None, **_ignored):
        async for dialog in self.get_dialogs(limit=limit or 0):
            yield dialog
    Client.iter_dialogs = iter_dialogs

    async def iter_participants(self, chat_id, limit=None, filter=None, **_ignored):
        kwargs = {"filter": filter} if filter is not None else {}
        async for member in self.get_chat_members(chat_id, limit=limit or 0, **kwargs):
            yield member.user
    Client.iter_participants = iter_participants

    async def send_read_acknowledge(self, chat_id, message=None, **_ignored):
        return await self.read_chat_history(chat_id)
    Client.send_read_acknowledge = send_read_acknowledge

    Client.inline_query = inline_query

    async def send_copy(self, chat_id, message, text=None, reply_to=None, **extra):
        """Re-send ``message`` (text or media) to ``chat_id``, optionally with new text."""
        with theme.untouched():
            def md(value):
                return getattr(value, "markdown", value) if value else ""
            if message.media and not message.web_page:
                caption = text if text is not None else md(message.caption)
                return await send_file(self, chat_id, message, caption=caption, reply_to=reply_to, **extra)
            body = text if text is not None else md(message.text)
            return await _send(self, chat_id, body, reply_to=reply_to, **extra)
    Client.send_copy = send_copy

    # ----- permissions (Telethon semantics: every flag defaults to "allowed")
    async def edit_permissions(self, chat_id, user_id, until_date=None, view_messages=True, send_messages=True,
                               send_media=True, send_stickers=True, send_gifs=True, send_games=True,
                               send_inline=True, embed_link_previews=True, send_polls=True, change_info=True,
                               invite_users=True, pin_messages=True, **_ignored):
        from datetime import datetime, timedelta
        from pyrogram.types import ChatPermissions
        if isinstance(until_date, (int, float)):
            until_date = timedelta(seconds=until_date)
        if view_messages is False:
            kwargs = {"until_date": datetime.now() + until_date if isinstance(until_date, timedelta) else until_date}
            return await self.ban_chat_member(chat_id, user_id, **{k: v for k, v in kwargs.items() if v})
        flags = [send_messages, send_media, send_stickers, send_gifs, send_games, send_inline,
                 embed_link_previews, send_polls, change_info, invite_users, pin_messages]
        if all(flag is not False for flag in flags):
            try:
                await self.unban_chat_member(chat_id, user_id)
            except Exception:
                pass
            full = ChatPermissions(
                can_send_messages=True, can_send_audios=True, can_send_documents=True, can_send_photos=True,
                can_send_videos=True, can_send_video_notes=True, can_send_voice_notes=True, can_send_polls=True,
                can_send_other_messages=True, can_add_web_page_previews=True, can_change_info=True,
                can_invite_users=True, can_pin_messages=True)
            return await self.restrict_chat_member(chat_id, user_id, full)
        perms = ChatPermissions(
            can_send_messages=send_messages is not False,
            can_send_audios=send_media is not False, can_send_documents=send_media is not False,
            can_send_photos=send_media is not False, can_send_videos=send_media is not False,
            can_send_video_notes=send_media is not False, can_send_voice_notes=send_media is not False,
            can_send_polls=send_polls is not False,
            can_send_other_messages=all(f is not False for f in (send_stickers, send_gifs, send_games, send_inline)),
            can_add_web_page_previews=embed_link_previews is not False,
            can_change_info=change_info is not False, can_invite_users=invite_users is not False,
            can_pin_messages=pin_messages is not False)
        if isinstance(until_date, timedelta):
            until_date = datetime.now() + until_date
        kwargs = {"until_date": until_date} if until_date else {}
        return await self.restrict_chat_member(chat_id, user_id, perms, **kwargs)
    Client.edit_permissions = edit_permissions

    # ----- uploads happen when the file is sent; remember the progress callback until then
    async def upload_file(self, file, progress_callback=None, **_ignored):
        return UploadedFile(file, progress_callback)
    Client.upload_file = upload_file

    async def iter_admin_log(self, chat_id, limit=0, join=None, leave=None, invite=None, **_ignored):
        from pyrogram.types import ChatEventLogFilters
        filters_ = ChatEventLogFilters(member_joins=bool(join) or None, member_invites=bool(invite) or None,
                                       member_leaves=bool(leave) or None)
        async for event in self.get_chat_event_log(chat_id, limit=limit, filters=filters_):
            yield event
    Client.iter_admin_log = iter_admin_log

    class _Action:
        def __init__(self, app, chat_id, action):
            self.app, self.chat_id = app, chat_id
            self.action = _ACTIONS.get(str(action).lower(), enums.ChatAction.TYPING)

        async def __aenter__(self):
            try:
                await self.app.send_chat_action(self.chat_id, self.action)
            except Exception:
                pass
            return self

        async def __aexit__(self, *exc):
            return False

    Client.action = lambda self, chat_id, action="typing": _Action(self, chat_id, action)


_ACTIONS = {
    "typing": enums.ChatAction.TYPING,
    "game": enums.ChatAction.PLAYING,
    "photo": enums.ChatAction.UPLOAD_PHOTO,
    "audio": enums.ChatAction.UPLOAD_AUDIO,
    "voice": enums.ChatAction.UPLOAD_AUDIO,
    "video": enums.ChatAction.UPLOAD_VIDEO,
    "file": enums.ChatAction.UPLOAD_DOCUMENT,
    "document": enums.ChatAction.UPLOAD_DOCUMENT,
    "sticker": enums.ChatAction.CHOOSE_STICKER,
    "contact": enums.ChatAction.CHOOSE_CONTACT,
    "location": enums.ChatAction.FIND_LOCATION,
    "record-video": enums.ChatAction.RECORD_VIDEO,
    "record-audio": enums.ChatAction.RECORD_AUDIO,
    "record-voice": enums.ChatAction.RECORD_AUDIO,
    "record-round": enums.ChatAction.RECORD_VIDEO_NOTE,
    "round": enums.ChatAction.UPLOAD_VIDEO_NOTE,
}


def install():
    theme.install(_parse_mode)
    _install_message()
    _install_callback()
    _install_inline()
    _install_client()
    _install_extras()


install()


def memory_file(data, name):
    stream = io.BytesIO(data if isinstance(data, bytes) else str(data).encode("utf-8"))
    stream.name = name
    return stream


__all__ = ["Button", "markup", "send_file", "get_entity", "memory_file", "mimetypes"]
