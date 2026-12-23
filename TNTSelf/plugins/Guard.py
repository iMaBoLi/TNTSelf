"""Group protection for chats where this account is an admin: captcha, anti flood/raid, warns."""
import asyncio
import random
import time
from datetime import datetime, timedelta

from pyrogram import enums
from pyrogram.types import ChatPermissions

from TNTSelf import client

__NAME__ = "Guard"
client.HELP.update({__NAME__: {
    "Help": "Group protection. The account must be an admin with delete and ban rights.",
    "Commands": {
        "{CMD}Guard <On-Off>": {"Help": "Captcha, anti flood and anti raid for this group."},
        "{CMD}GuardLink <On-Off>": {"Help": "Delete links sent by members."},
        "{CMD}GuardStatus": {"Help": "Show the protection settings of this group."},
        "{CMD}Warn": {"Help": "Warn a user (reply or id). The third warn mutes for 24 hours."},
        "{CMD}UnWarn": {"Help": "Clear the warns of a user."},
    },
}})

KEY = "GUARD_CHATS"
CAPTCHA_TIME = 90
FLOOD_COUNT, FLOOD_SECONDS, FLOOD_MUTE = 7, 8, 3600
RAID_COUNT, RAID_SECONDS, RAID_TIME = 8, 30, 600
WARN_LIMIT, WARN_MUTE = 3, 86400

PENDING = {}   # (account, chat, user) -> captcha data
FLOOD = {}     # (account, chat, user) -> recent message times
JOINS = {}     # (account, chat) -> recent join times
RAIDS = {}     # (account, chat) -> end of raid mode
ADMINS = {}    # (account, chat) -> (loaded at, ids)
TASKS = set()


def spawn(work):
    task = asyncio.create_task(work)
    TASKS.add(task)
    task.add_done_callback(TASKS.discard)
    return task


def settings(app, chat_id):
    return (app.DB.get_key(KEY) or {}).get(str(chat_id)) or {}


def save_setting(app, chat_id, name, value):
    chats = app.DB.get_key(KEY) or {}
    chats.setdefault(str(chat_id), {})[name] = value
    app.DB.set_key(KEY, chats)


def mention(user):
    name = (user.first_name or str(user.id)).replace("[", "").replace("]", "")[:30]
    return f"[{name}](tg://user?id={user.id})"


async def admins(app, chat_id):
    key = (app.me.id, chat_id)
    loaded, ids = ADMINS.get(key, (0, set()))
    if time.time() - loaded > 300:
        ids = {m.user.id async for m in app.get_chat_members(
            chat_id, filter=enums.ChatMembersFilter.ADMINISTRATORS) if m.user}
        ADMINS[key] = (time.time(), ids)
    return ids


async def mute(app, chat_id, user_id, seconds):
    await app.restrict_chat_member(chat_id, user_id, ChatPermissions(can_send_messages=False),
                                   until_date=datetime.now() + timedelta(seconds=seconds))


async def kick(app, chat_id, user_id):
    await app.ban_chat_member(chat_id, user_id)
    await app.unban_chat_member(chat_id, user_id)


async def notice(app, chat_id, text, seconds=20):
    message = await app.send_message(chat_id, text)

    async def remove():
        await asyncio.sleep(seconds)
        try:
            await message.delete()
        except Exception:
            pass
    spawn(remove())


async def add_warn(app, chat_id, user):
    warns = app.DB.get_key("GUARD_WARNS") or {}
    key = f"{chat_id}:{user.id}"
    count = warns.get(key, 0) + 1
    if count >= WARN_LIMIT:
        await mute(app, chat_id, user.id, WARN_MUTE)
        warns.pop(key, None)
        text = f"{mention(user)} به دلیل {WARN_LIMIT} اخطار، ۲۴ ساعت ساکت شد."
    else:
        warns[key] = count
        text = f"{mention(user)} اخطار گرفت ({count}/{WARN_LIMIT})."
    app.DB.set_key("GUARD_WARNS", warns)
    await notice(app, chat_id, text)


@client.Command(command=r"Guard(Link)?\s+(On|Off)")
async def guard_mode(event):
    if not event.is_group:
        return await event.edit(client.STRINGS["only"]["Group"])
    link, mode = event.pattern_match.group(1), event.pattern_match.group(2).title()
    save_setting(event.client, event.chat_id, "link" if link else "on", mode == "On")
    await event.edit(f"**{'قفل لینک' if link else 'محافظ گروه'}:** `{mode}`")


@client.Command(command="GuardStatus")
async def guard_status(event):
    current = settings(event.client, event.chat_id)
    raid = RAIDS.get((event.client.me.id, event.chat_id), 0) > time.time()
    await event.edit(f"**محافظ:** `{'On' if current.get('on') else 'Off'}`\n"
                     f"**قفل لینک:** `{'On' if current.get('link') else 'Off'}`\n"
                     f"**حالت حمله:** `{'On' if raid else 'Off'}`")


@client.Command(command="Warn", userid=True)
async def warn(event):
    if not event.is_group or not event.userid:
        return await event.edit("روی پیام کاربر ریپلای کنید.")
    if event.userid in await admins(event.client, event.chat_id) or event.userid == event.client.me.id:
        return await event.edit("به مدیران اخطار داده نمی‌شود.")
    user = await event.client.get_users(event.userid)
    chat_id = event.chat_id
    await event.delete()
    await add_warn(event.client, chat_id, user)


@client.Command(command="UnWarn", userid=True)
async def unwarn(event):
    if not event.userid:
        return await event.edit("روی پیام کاربر ریپلای کنید.")
    warns = event.client.DB.get_key("GUARD_WARNS") or {}
    warns.pop(f"{event.chat_id}:{event.userid}", None)
    event.client.DB.set_key("GUARD_WARNS", warns)
    await event.edit("اخطارهای کاربر پاک شد.")


async def captcha_timeout(app, chat_id, user_id):
    await asyncio.sleep(CAPTCHA_TIME)
    data = PENDING.pop((app.me.id, chat_id, user_id), None)
    if data:
        await data["message"].delete()
        await kick(app, chat_id, user_id)


@client.ChatAction()
async def guard_join(event):
    app, chat_id = event.client, event.chat_id
    if not event.user_joined or not settings(app, chat_id).get("on"):
        return
    key, now = (app.me.id, chat_id), time.time()
    joiners = [u for u in event.users if not u.is_bot and u.id != app.me.id]
    # People added by an admin are trusted.
    if not joiners or (event.added_by and event.added_by.id in await admins(app, chat_id)):
        return
    JOINS[key] = [t for t in JOINS.get(key, []) if now - t < RAID_SECONDS] + [now] * len(joiners)
    if len(JOINS[key]) >= RAID_COUNT and RAIDS.get(key, 0) < now:
        RAIDS[key] = now + RAID_TIME
        await app.send_message(chat_id, "**حمله گروهی تشخیص داده شد.** تا ۱۰ دقیقه عضوهای جدید اخراج می‌شوند.")
    for user in joiners:
        if RAIDS.get(key, 0) > now:
            await kick(app, chat_id, user.id)
            continue
        a, b = random.randint(2, 9), random.randint(2, 9)
        message = await app.send_message(
            chat_id, f"{mention(user)} خوش آمدید. برای تأیید، تا {CAPTCHA_TIME} ثانیه جواب را بفرستید: "
                     f"**{a} + {b}**")
        pending_key = (app.me.id, chat_id, user.id)
        old = PENDING.pop(pending_key, None)
        if old:
            old["task"].cancel()
        PENDING[pending_key] = {"answer": a + b, "message": message,
                                "task": spawn(captcha_timeout(app, chat_id, user.id))}


@client.Command(onlysudo=False)
async def guard_messages(event):
    app, chat_id, user = event.client, event.chat_id, event.from_user
    if event.out or not user or user.is_bot or event.service or not event.is_group:
        return
    current = settings(app, chat_id)
    if not current.get("on") and not current.get("link"):
        return
    key = (app.me.id, chat_id, user.id)
    data = PENDING.get(key)
    if data:
        text = (event.text or "").strip()
        if text.isdigit() and int(text) == data["answer"]:
            PENDING.pop(key)
            data["task"].cancel()
            await data["message"].delete()
            await notice(app, chat_id, f"{mention(user)} تأیید شد.", 10)
        return await event.delete()
    if user.id in await admins(app, chat_id):
        return
    entities = event.entities or event.caption_entities or []
    linked = any(e.type in (enums.MessageEntityType.URL, enums.MessageEntityType.TEXT_LINK) for e in entities)
    if current.get("link") and linked:
        return await event.delete()
    if not current.get("on") or event.edit_date:
        return
    now = time.time()
    times = [t for t in FLOOD.get(key, []) if now - t < FLOOD_SECONDS] + [now]
    FLOOD[key] = times
    if len(times) >= FLOOD_COUNT:
        FLOOD.pop(key, None)
        await mute(app, chat_id, user.id, FLOOD_MUTE)
        await notice(app, chat_id, f"{mention(user)} به دلیل ارسال پشت سر هم، یک ساعت ساکت شد.")
        await add_warn(app, chat_id, user)
