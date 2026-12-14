import asyncio
import os
import secrets

import requests
from PIL import Image, ImageColor

from TNTSelf import client

__NAME__ = "RemoveBg"
__INFO__ = {
    "Help": "Remove or replace the background of photos with remove.bg.",
    "Commands": {
        "{CMD}SetRmBgKey <Key>": {"Help": "Save your remove.bg API key.", "Input": {"<Key>": "RemoveBg Key"}},
        "{CMD}RmBg [Size]": {"Help": "Remove the background. Size: preview (free, small), auto (default), full (max quality).",
                              "Reply": ["Photo"]},
        "{CMD}RmBgColor <Color> [Size]": {"Help": "Remove the background and fill it with a color (name or #hex), e.g. RmBgColor #ffffff",
                                           "Reply": ["Photo"]},
        "{CMD}RmBgImage": {"Help": "Reply to a photo; the photo you replied to is cut out and placed on your saved background (SetRmBgBack).",
                           "Reply": ["Photo"]},
        "{CMD}SetRmBgBack": {"Help": "Save a photo as the background used by RmBgImage.", "Reply": ["Photo"]},
        "{CMD}RmBgCredits": {"Help": "Show your remove.bg credits."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "setapi": "**{STR} The RemoveBg ApiKey** ( `{}` ) **Has Been Saved!**",
    "notsave": "**{STR} The RemoveBg ApiKey Is Not Saved!**\nGet a free key at remove.bg and use `SetRmBgKey`.",
    "notcom": "**{STR} The Remove Background Not Completed!**\n**Error:** ( `{}` )",
    "caption": "**{STR} The Remove Background From Photo Completed!**",
    "badcolor": "**{STR} Invalid color.** Use a name (`white`) or hex (`#ffffff`).",
    "credits": "**{STR} RemoveBG Credits:**\n\n**Total:** `{}`\n**Subscription:** `{}`\n**Pay-as-you-go:** `{}`\n**Free API calls:** `{}`",
    "setback": "**{STR} Background image saved!**",
    "noback": "**{STR} No background saved.** Use `SetRmBgBack` on a photo first.",
}
SIZES = {"preview": "preview", "small": "preview", "auto": "auto", "full": "full", "hd": "full", "4k": "4k"}


def _mask(response):
    if response.status_code == requests.codes.ok:
        return True, response.content
    try:
        message = response.json()["errors"][0].get("title") or "Unknown Error"
    except Exception:
        message = f"HTTP {response.status_code}"
    return False, message


def removebg(apikey, photo, newphoto, size="auto", bg_color=None):
    with open(photo, "rb") as image:
        data = {"size": size}
        if bg_color:
            data["bg_color"] = bg_color.lstrip("#")
        response = requests.post("https://api.remove.bg/v1.0/removebg", files={"image_file": image}, data=data,
                                 headers={"X-Api-Key": str(apikey)}, timeout=(10, 120))
    ok, content = _mask(response)
    if not ok:
        return False, content
    with open(newphoto, "wb") as out:
        out.write(content)
    return True, newphoto


def compose(cutout, background, output):
    fg = Image.open(cutout).convert("RGBA")
    bg = Image.open(background).convert("RGBA")
    scale = max(fg.width / bg.width, fg.height / bg.height)
    bg = bg.resize((round(bg.width * scale), round(bg.height * scale)))
    left, top = (bg.width - fg.width) // 2, (bg.height - fg.height) // 2
    bg = bg.crop((left, top, left + fg.width, top + fg.height))
    bg.alpha_composite(fg)
    bg.convert("RGB").save(output, "JPEG", quality=95)
    return output


def credits(apikey):
    r = requests.get("https://api.remove.bg/v1.0/account", headers={"X-Api-Key": str(apikey)}, timeout=20)
    r.raise_for_status()
    return r.json()["data"]["attributes"]


@client.Command(command="SetRmBgKey (.*)")
async def savebgapi(event):
    api = event.pattern_match.group(1).strip()
    event.client.DB.set_key("RMBG_API_KEY", api)
    await event.edit(client.getstrings(STRINGS)["setapi"].format(api[:4] + "…" + api[-3:]))


async def _process(event, size="auto", color=None, background=False):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo", "File"]):
        return await event.edit(reply)
    apikey = event.client.DB.get_key("RMBG_API_KEY")
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    backpath = None
    if background:
        info = event.client.DB.get_key("RMBG_BACK")
        if not info:
            return await event.edit(client.getstrings(STRINGS)["noback"])
        try:
            msg = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
            backpath = await msg.download_media(event.client.PATH + f"RmBgBack-{secrets.token_hex(3)}")
        except Exception:
            return await event.edit(client.getstrings(STRINGS)["noback"])
    photo = newphoto = final = None
    try:
        photo = await event.reply_message.download_media(event.client.PATH)
        newphoto = event.client.PATH + f"RemoveBG-{secrets.token_hex(3)}.png"
        state, result = await asyncio.to_thread(removebg, apikey, photo, newphoto, size, color)
        if not state:
            return await event.edit(client.getstrings(STRINGS)["notcom"].format(str(result).replace("`", "'")[:150]))
        final = newphoto
        if background:
            final = event.client.PATH + f"RmBgMerged-{secrets.token_hex(3)}.jpg"
            await asyncio.to_thread(compose, newphoto, backpath, final)
        caption = client.getstrings(STRINGS)["caption"]
        await event.client.send_file(event.chat_id, final, caption=caption)
        await event.client.send_file(event.chat_id, final, force_document=True)
        await event.delete()
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["notcom"].format(str(exc).replace("`", "'")[:150]))
    finally:
        for path in (photo, newphoto, final, backpath):
            if path and os.path.exists(path):
                os.remove(path)


@client.Command(command=r"RmBg(?: (\w+))?", limitCmd=30)
async def rmbg(event):
    size = SIZES.get((event.pattern_match.group(1) or "auto").lower())
    if not size:
        return await event.edit("**⚠️ Size must be:** `preview` | `auto` | `full`")
    await _process(event, size)


@client.Command(command=r"RmBgColor (\S+)(?: (\w+))?", limitCmd=30)
async def rmbgcolor(event):
    color = event.pattern_match.group(1)
    try:
        r, g, b = ImageColor.getrgb(color)[:3]
    except ValueError:
        return await event.edit(client.getstrings(STRINGS)["badcolor"])
    size = SIZES.get((event.pattern_match.group(2) or "auto").lower(), "auto")
    await _process(event, size, f"{r:02x}{g:02x}{b:02x}")


@client.Command(command="SetRmBgBack")
async def setrmbgback(event):
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    event.client.DB.set_key("RMBG_BACK", await event.reply_message.save())
    await event.edit(client.getstrings(STRINGS)["setback"])


@client.Command(command="RmBgImage", limitCmd=30)
async def rmbgimage(event):
    await _process(event, "auto", None, True)


@client.Command(command="RmBgCredits")
async def rmbgcredits(event):
    apikey = event.client.DB.get_key("RMBG_API_KEY")
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    try:
        info = await asyncio.to_thread(credits, apikey)
        c = info.get("credits", {})
        api = info.get("api", {})
        await event.edit(client.getstrings(STRINGS)["credits"].format(c.get("total"), c.get("subscription"), c.get("payg"), api.get("free_calls")))
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["notcom"].format(str(exc)[:150]))
