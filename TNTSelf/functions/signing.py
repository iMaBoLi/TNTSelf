"""Shared pieces of the Sign and Channel Sign plugins."""
import asyncio
import random
import re

from pyrogram import enums

from TNTSelf import client
from TNTSelf.plugins.Variebels import add_items
from TNTSelf.theme import Raw, untouched

CAPTIONABLE = {
    enums.MessageMediaType.PHOTO, enums.MessageMediaType.VIDEO, enums.MessageMediaType.DOCUMENT,
    enums.MessageMediaType.AUDIO, enums.MessageMediaType.VOICE, enums.MessageMediaType.ANIMATION,
}
VARIABLES = ["TIME", "TIME12", "DATE", "GDATE", "DAY", "MONTH", "PART", "HEART", "RANDOM{a,b}",
             "RANDNUM{1-9}", "CHATTITLE", "CHATUSERNAME", "USERSCOUNT", "POSTNUM", "POSTLINK"]


def markdown_of(message):
    """Text or caption of a message with its formatting kept."""
    current = message.text or message.caption or ""
    return str(getattr(current, "markdown", current))


def can_sign(message):
    if message.forward_origin:
        return False
    if message.text:
        return True
    return message.media in CAPTIONABLE


async def album_leader(message):
    """In an album only one message is signed: the captioned one, or else the first."""
    if not message.media_group_id:
        return True
    await asyncio.sleep(1.5)
    try:
        group = await message.client.get_media_group(message.chat_id, message.id)
    except Exception:
        return bool(message.caption)
    target = next((item for item in group if item.caption), group[0])
    return target.id == message.id


async def render(message, template, number=None):
    """Fill the variables of a sign text."""
    text = template
    if number is not None:
        text = text.replace("POSTNUM", str(number))
    text = text.replace("POSTLINK", message.link or "")
    chat = message.chat if re.search("CHATTITLE|CHATMEN|CHATUSERNAME|USERSCOUNT", text) else None
    return await add_items(text, time=True, event=message, chat=chat)


def join(current, sign, position="bottom", gap=1):
    if not current:
        return sign
    space = "\n" * (int(gap) + 1)
    return sign + space + current if position == "top" else current + space + sign


async def apply(message, sign, position="bottom", gap=1):
    """Edit ``message`` so it carries ``sign``."""
    newtext = join(markdown_of(message), sign, position, gap)
    options = {}
    if message.text and not message.web_page:
        options["link_preview"] = False
    with untouched():
        await message.edit(Raw(newtext), **options)


def pick(value):
    """A sign entry is one text or a list of texts to choose from."""
    if isinstance(value, list):
        return random.choice(value) if value else None
    return value or None


def reply_source(event):
    """Text given to a command, or the formatted text of the replied message."""
    given = (event.pattern_match.group(1) or "").strip() if event.pattern_match else ""
    if given:
        return given
    reply = event.reply_message
    return markdown_of(reply) if reply else ""

