from TNTSelf import client
import asyncio
import requests
import os
import secrets

__NAME__ = "RemoveBg"
__INFO__ = {
    "Help": "To Remove Background From Your Photos!",
    "Commands": {
        "{CMD}SetRmBgKey <Key>": {
            "Help": "To Setting RemoveBg Key",
            "Input": {
                "<Key>": "RemoveBg Key"
            }
        },
        "{CMD}RmBg": {
            "Help": "To Remove Background",
            "Reply": [
                "Photo"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "setapi": "**{STR} The RemoveBg ApiKey** ( `{}` ) **Has Been Saved!**",
    "notsave": "**{STR} The RemoveBg ApiKey Is Not Saved!**",
    "notcom": "**{STR} The Remove Background Not Completed!**\n**Error:** ( `{}` )",
    "caption": "**{STR} The Remove Background From Photo Completed!**"
}

def removebg(apikey, photo, newphoto):
    with open(photo, "rb") as image:
        response = requests.post(
            "https://api.remove.bg/v1.0/removebg",
            files={"image_file": image},
            data={"size": "auto"},
            headers={"X-Api-Key": str(apikey)},
            timeout=(10, 90),
        )
    if response.status_code == requests.codes.ok:
        with open(newphoto, "wb") as out:
            out.write(response.content)
        return True, newphoto
    try:
        message = response.json()["errors"][0].get("title") or "Unknown Error"
    except Exception:
        message = "Unknown Error"
    return False, message

@client.Command(command="SetRmBgKey (.*)")
async def savebgapi(event):
    await event.edit(client.STRINGS["wait"])
    api = event.pattern_match.group(1).strip()
    event.client.DB.set_key("RMBG_API_KEY", api)
    await event.edit(client.getstrings(STRINGS)["setapi"].format(api))

@client.Command(command="RmBg", limitCmd=30)
async def rmbg(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    apikey = event.client.DB.get_key("RMBG_API_KEY")
    if not apikey:
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    photo = newphoto = None
    try:
        photo = await event.reply_message.download_media(event.client.PATH)
        newphoto = event.client.PATH + f"RemoveBG-{secrets.token_hex(3)}.png"
        state, result = await asyncio.to_thread(removebg, apikey, photo, newphoto)
        if not state:
            return await event.edit(client.getstrings(STRINGS)["notcom"].format(str(result).replace("`", "'")[:150]))
        caption = client.getstrings(STRINGS)["caption"]
        await event.client.send_file(event.chat_id, newphoto, caption=caption)
        await event.client.send_file(event.chat_id, newphoto, force_document=True, caption=caption)
        await event.delete()
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["notcom"].format(str(exc).replace("`", "'")[:150]))
    finally:
        for path in (photo, newphoto):
            if path and os.path.exists(path):
                os.remove(path)
