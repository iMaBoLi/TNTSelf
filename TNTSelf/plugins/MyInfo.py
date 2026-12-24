from TNTSelf import client
import os

__NAME__ = "My Info"
__INFO__ = {
    "Help": "To Get Information Of Your Own Account!",
    "Commands": {
        "{CMD}MyInfo": {
            "Help": "To Get Full Info Of Your Account",
            "Note": "Shows ID, Name, Username, Phone, Bio, Premium State, Data Center, Profile Photo Count And Your Profile Photo."
        },
        "{CMD}MyId": {"Help": "To Get ID Of Your Account"},
        "{CMD}MyName": {"Help": "To Get Name Of Your Account"},
        "{CMD}MyBio": {"Help": "To Get Biography Of Your Account"},
        "{CMD}MyUsername": {"Help": "To Get Username Of Your Account"},
        "{CMD}MyPhone": {"Help": "To Get Phone Of Your Account"},
        "{CMD}MyProfile": {"Help": "To Get Current Profile Picture Of Your Account"},
        "{CMD}MyPhotos": {
            "Help": "To Get All Profile Pictures Of Your Account",
            "Note": "Sends Up To 30 Of Your Profile Pictures As Albums."
        },
        "{CMD}MyLink": {"Help": "To Get Link Of Your Account"},
        "{CMD}MyDC": {"Help": "To Get Data Center Of Your Account"},
        "{CMD}MyStatus": {
            "Help": "To Get Badges Of Your Account",
            "Note": "Premium, Verified, Scam, Fake, Restricted And Deleted Flags."
        },
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "info": ("**{STR} Your Profile Info:**\n\n"
             "   **{STR} ID:** ( `{id}` )\n"
             "   **{STR} Name:** ( `{name}` )\n"
             "   **{STR} UserName:** ( `{username}` )\n"
             "   **{STR} Phone:** ( `{phone}` )\n"
             "   **{STR} Biography:** ( `{bio}` )\n"
             "   **{STR} Premium:** ( `{premium}` )\n"
             "   **{STR} Data Center:** ( `{dc}` )\n"
             "   **{STR} Profile Photos:** ( `{photos}` )\n"
             "   **{STR} Link:** ( {link} )"),
    "id": "**{STR} Your ID:** ( `{}` )",
    "name": "**{STR} Your Name:** ( `{}` )",
    "username": "**{STR} Your UserName:** ( `{}` )",
    "bio": "**{STR} Your Biography:** ( `{}` )",
    "phone": "**{STR} Your Phone:** ( `{}` )",
    "link": "**{STR} Your Link:** ( {} )",
    "dc": "**{STR} Your Data Center:** ( `{}` )",
    "status": ("**{STR} Your Account Status:**\n\n"
               "   **{STR} Premium:** ( `{premium}` )\n"
               "   **{STR} Verified:** ( `{verified}` )\n"
               "   **{STR} Scam:** ( `{scam}` )\n"
               "   **{STR} Fake:** ( `{fake}` )\n"
               "   **{STR} Restricted:** ( `{restricted}` )\n"
               "   **{STR} Deleted:** ( `{deleted}` )"),
    "notprof": "**{STR} You Profile Photos IS Empty!**",
    "profile": "**{STR} Your Current Profile!**",
    "photos": "**{STR} Your Profile Photos:** ( `{}` )",
    "failed": "**{STR} Could Not Get Your Info:** `{}`",
}

MAXPHOTOS = 30


def yesno(value):
    return "Yes" if value else "No"


def fileid(photo):
    """Profile photo objects differ between Kurigram versions: Photo has file_id, ChatPhoto has big_file_id."""
    for name in ("file_id", "big_file_id", "small_file_id"):
        value = getattr(photo, name, None)
        if value:
            return value
    return None


async def download(event, photo):
    source = fileid(photo)
    if not source:
        return None
    try:
        return await event.client.download_media(source, file=event.client.PATH)
    except Exception as exc:
        client.LOGS.warning("MyInfo photo download failed: %s", exc)
        return None


async def firstphoto(event):
    async for photo in event.client.get_chat_photos("me", limit=1):
        return await download(event, photo)
    return None


async def countphotos(event):
    try:
        return await event.client.get_chat_photos_count("me")
    except Exception:
        try:
            return len([photo async for photo in event.client.get_chat_photos("me", limit=100)])
        except Exception:
            return 0


def cleanup(*paths):
    for path in paths:
        if isinstance(path, str) and os.path.isfile(path):
            try:
                os.remove(path)
            except OSError:
                pass


@client.Command(command="My(Info|Id|Name|Bio|Username|Phone|Profile|Photos|Link|DC|Status)")
async def myinfo(event):
    await event.edit(client.STRINGS["wait"])
    kind = event.pattern_match.group(1).lower()
    strings = client.getstrings(STRINGS)
    paths = []
    try:
        me = await event.client.get_me()
        name = " ".join(part for part in (me.first_name, me.last_name) if part) or "---"
        username = f"@{me.username}" if me.username else "---"
        phone = f"+{me.phone_number}" if getattr(me, "phone_number", None) else "---"
        link = f"https://t.me/{me.username}" if me.username else f"tg://user?id={me.id}"
        dc = getattr(me, "dc_id", None) or "---"

        if kind == "photos":
            photos = [photo async for photo in event.client.get_chat_photos("me", limit=MAXPHOTOS)]
            if not photos:
                return await event.edit(strings["notprof"])
            for photo in photos:
                path = await download(event, photo)
                if path:
                    paths.append(path)
            if not paths:
                return await event.edit(strings["notprof"])
            for start in range(0, len(paths), 9):
                await event.client.send_file(event.chat_id, paths[start:start + 9],
                                             caption=strings["photos"].format(len(paths)) if start == 0 else None)
            return await event.delete()

        if kind == "info":
            try:
                chat = await event.client.get_chat("me")
                bio = getattr(chat, "bio", None) or "---"
            except Exception:
                bio = "---"
            photo = await firstphoto(event)
            if photo:
                paths.append(photo)
            text = strings["info"].format(
                id=me.id, name=name, username=username, phone=phone, bio=bio,
                premium=yesno(getattr(me, "is_premium", False)), dc=dc, photos=await countphotos(event), link=link)
            await event.respond(text, file=photo)
            return await event.delete()

        if kind == "status":
            text = strings["status"].format(
                premium=yesno(getattr(me, "is_premium", False)), verified=yesno(getattr(me, "is_verified", False)),
                scam=yesno(getattr(me, "is_scam", False)), fake=yesno(getattr(me, "is_fake", False)),
                restricted=yesno(getattr(me, "is_restricted", False)), deleted=yesno(getattr(me, "is_deleted", False)))
            return await event.edit(text)

        if kind == "profile":
            photo = await firstphoto(event)
            if not photo:
                return await event.edit(strings["notprof"])
            paths.append(photo)
            await event.respond(strings["profile"], file=photo)
            return await event.delete()

        if kind == "bio":
            chat = await event.client.get_chat("me")
            value = getattr(chat, "bio", None) or "---"
        else:
            value = {"id": me.id, "name": name, "username": username, "phone": phone, "link": link, "dc": dc}[kind]
        await event.edit(strings[kind].format(value))
    except Exception as exc:
        await event.edit(strings["failed"].format(str(exc)[:200]))
    finally:
        cleanup(*paths)
