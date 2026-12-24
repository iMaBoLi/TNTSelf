import os
import random
import secrets
import time

from pyrogram import raw
from pyrogram.file_id import FileId

from TNTSelf import client

__NAME__ = "Random Profile"
__INFO__ = {
    "Help": "To Set A Random One Of Your Current Profile Photos As Your Main Profile Photo!",
    "Commands": {
        "{CMD}RandProfile": {
            "Help": "To Pick A Random Photo From Your Profile Photos And Make It The Main Photo",
            "Note": "The Photo Is Moved To The Front Without Uploading A Copy. You Need At Least 2 Profile Photos."
        },
        "{CMD}RandProfileMode <On-Off>": {
            "Help": "To Turn On-Off Changing The Main Profile Photo Randomly On A Schedule",
            "Note": "Also Available In The Panel Under Profile As Random Profile."
        },
        "{CMD}RandProfileEvery <Minutes>": {
            "Help": "To Set How Often The Scheduled Random Profile Changes",
            "Input": {
                "<Minutes>": "Minutes Between Changes ( 5 To 10080, Default 60 )"
            }
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "set": "**{STR} A Random Profile Photo Is Now Your Main Photo!**\n\n**{STR} Photo:** ( `{}` ) **Of** ( `{}` )",
    "few": "**{STR} You Need At Least 2 Profile Photos!**",
    "mode": "**{STR} The Random Profile Mode Has Been {}!**",
    "every": "**{STR} The Random Profile Interval Was Set To** ( `{}` ) **Minutes!**",
    "badevery": "**{STR} The Interval Must Be Between 5 And 10080 Minutes!**",
    "failed": "**{STR} Could Not Change The Profile Photo:** `{}`",
}

MODE_KEY, EVERY_KEY, LAST_KEY = "RANDPROF_MODE", "RANDPROF_EVERY", "RANDPROF_LAST"


async def pick_random(app):
    """Move a random non-main profile photo to the front. Returns (index, total) or None."""
    photos = [p async for p in app.get_chat_photos("me", limit=100)]
    if len(photos) < 2:
        return None
    index = random.randrange(1, len(photos))
    photo = photos[index]
    try:
        fid = FileId.decode(photo.file_id)
        promote = raw.types.InputPhoto(id=fid.media_id, access_hash=fid.access_hash, file_reference=fid.file_reference)
        await app.invoke(raw.functions.photos.UpdateProfilePhoto(id=promote))
    except Exception:
        path = await app.download_media(photo.file_id, file_name=app.PATH + f"RandProfile-{secrets.token_hex(3)}.jpg")
        try:
            await app.set_profile_photo(photo=path)
        finally:
            if path and os.path.exists(path):
                os.remove(path)
    return index + 1, len(photos)


@client.Command(command="RandProfile")
async def randprofile(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    try:
        result = await pick_random(event.client)
    except Exception as exc:
        return await event.edit(strings["failed"].format(str(exc).replace("`", "'")[:150]))
    if not result:
        return await event.edit(strings["few"])
    await event.edit(strings["set"].format(*result))


@client.Command(command="RandProfileMode (On|Off)")
async def randprofilemode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key(MODE_KEY, change)
    await event.edit(client.getstrings(STRINGS)["mode"].format("Activated" if change == "ON" else "DeActivated"))


@client.Command(command=r"RandProfileEvery (\d+)")
async def randprofileevery(event):
    await event.edit(client.STRINGS["wait"])
    minutes = int(event.pattern_match.group(1))
    if not 5 <= minutes <= 10080:
        return await event.edit(client.getstrings(STRINGS)["badevery"])
    event.client.DB.set_key(EVERY_KEY, minutes)
    await event.edit(client.getstrings(STRINGS)["every"].format(minutes))


async def randprofiletick():
    now = time.time()
    for uid, account in list(client.clients.items()):
        try:
            db = account.DB
            if db.get_key(MODE_KEY) != "ON":
                continue
            every = int(db.get_key(EVERY_KEY) or 60) * 60
            if now - float(db.get_key(LAST_KEY) or 0) < every - 30:
                continue
            db.set_key(LAST_KEY, now)
            await pick_random(account)
        except Exception:
            client.LOGS.exception("Random Profile failed for %s", uid)


client.scheduler.add_job(randprofiletick, "cron", minute="*/1", max_instances=1, coalesce=True)
