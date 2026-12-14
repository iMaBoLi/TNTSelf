"""Tiny conversation helper: wait for the next private message of a user."""
from __future__ import annotations

import asyncio

from pyrogram import filters
from pyrogram.handlers import MessageHandler

WAITERS: dict[tuple[int, int], asyncio.Future] = {}


class AlreadyWaiting(Exception):
    """A prompt for this chat/user is already pending."""


def waiting(chat_id, user_id=None) -> bool:
    user_id = chat_id if user_id is None else user_id
    return (int(chat_id), int(user_id)) in WAITERS


async def ask(app, chat_id, prompt=None, user_id=None, timeout=180, **send_kwargs):
    """Send ``prompt`` (optional) and return the next message from the user.

    Raises asyncio.TimeoutError or AlreadyWaiting.
    """
    chat_id = int(chat_id)
    key = (chat_id, int(chat_id if user_id is None else user_id))
    if key in WAITERS:
        raise AlreadyWaiting()
    future = asyncio.get_running_loop().create_future()
    WAITERS[key] = future
    try:
        if prompt:
            await app.send_message(chat_id, prompt, **send_kwargs)
        return await asyncio.wait_for(future, timeout)
    finally:
        WAITERS.pop(key, None)


async def _collector(app, message):
    sender = message.from_user.id if message.from_user else None
    future = WAITERS.get((message.chat.id, sender))
    if future is not None and not future.done():
        future.set_result(message)
        message.stop_propagation()


def install(app):
    """Register the collector in a group that runs before every other handler."""
    app.add_handler(MessageHandler(_collector, filters.incoming & filters.private), group=-5)
