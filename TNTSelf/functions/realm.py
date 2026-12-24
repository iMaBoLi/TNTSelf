"""Send saved content to the realm chat; in a topic group every kind gets its own topic."""
import asyncio

from pyrogram import enums
from pyrogram.errors import RPCError

from TNTSelf import client

KEY = "REALM_TOPICS"
NAMES = {"antidelete": "Anti Delete", "voice": "Auto Voice", "secretary": "Secretary", "alerts": "Alerts"}
LOCKS = {}  # account -> lock, so two messages do not create the same topic twice
GONE = ("TOPIC_DELETED", "TOPIC_ID_INVALID", "MESSAGE_ID_INVALID")


async def topic_of(app, kind):
    """The topic id for ``kind``, created on first use. None when the realm has no topics."""
    realm = app.REALM
    if realm == app.me.id:
        return None
    async with LOCKS.setdefault(app.me.id, asyncio.Lock()):
        data = app.DB.get_key(KEY) or {}
        if data.get("chat") != realm:
            data = {"chat": realm, "ids": {}}
        if kind in data["ids"]:
            return data["ids"][kind]
        try:
            chat = await app.get_chat(realm)
            if chat.type != enums.ChatType.FORUM and not getattr(chat, "is_forum", False):
                return None
            data["ids"][kind] = (await app.create_forum_topic(realm, NAMES[kind])).id
        except Exception as exc:  # no right to manage topics: keep using the main chat
            client.LOGS.warning("Realm topic %s could not be created: %s", kind, exc)
            return None
        app.DB.set_key(KEY, data)
        return data["ids"][kind]


async def send(app, kind, method, *args, **kwargs):
    """Call ``app.<method>(realm, ...)`` inside the topic of ``kind``."""
    sender = getattr(app, method)
    topic = await topic_of(app, kind)
    if not topic:
        return await sender(app.REALM, *args, **kwargs)
    try:
        return await sender(app.REALM, *args, message_thread_id=topic, **kwargs)
    except RPCError as exc:
        if not any(code in str(exc) for code in GONE):
            raise
        data = app.DB.get_key(KEY) or {}
        data.get("ids", {}).pop(kind, None)  # the topic was deleted: make it again
        app.DB.set_key(KEY, data)
        topic = await topic_of(app, kind)
        return await sender(app.REALM, *args, **({"message_thread_id": topic} if topic else {}), **kwargs)
