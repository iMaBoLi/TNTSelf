from TNTSelf import client
import os

__NAME__ = "My Info"
__INFO__ = {
    "Help": "To Get Account Information!",
    "Commands": {
        "{CMD}MyInfo": {
            "Help": "To Get Full Info Of Your Account"
        },
        "{CMD}MyId": {
            "Help": "To Get ID Of Your Account"
        },
        "{CMD}MyName": {
            "Help": "To Get Name Of Your Account"
        },
        "{CMD}MyBio": {
            "Help": "To Get Biography Of Your Account"
        },
        "{CMD}MyUsername": {
            "Help": "To Get Username Of Your Account"
        },
        "{CMD}MyPhone": {
            "Help": "To Get Phone Of Your Account"
        },
        "{CMD}MyProfile": {
            "Help": "To Get Profile Picture Of Your Account"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
   "info": "**{STR} Your Profile Info:**\n\n   **{STR} ID:** ( `{}` )\n   **{STR} Name:** ( `{}` )\n   **{STR} UserName:** ( `{}` )\n   **{STR} Biography:** ( `{}` )",
    "id": "**{STR} Your ID:** ( `{}` )",
    "name": "**{STR} Your Name:** ( `{}` )",
    "username": "**{STR} Your UserName:** ( `{}` )",
    "bio": "**{STR} Your Biography:** ( `{}` )",
    "phone": "**{STR} Your Phone:** ( `{}` )",
    "notprof": "**{STR} You Profile Photos iS Empty!**",
    "profile": "**{STR} Your First Profile!**",
}

@client.Command(command="My(iNfo|iD|Name|Bio|Username|Phone|Profile)")
async def myinfo(event):
    await event.edit(client.STRINGS["wait"])
    type = event.pattern_match.group(1).lower()
    info = await event.client.get_me()
    uinfo = await event.client.get_chat("me")
    about = uinfo.bio
    name = f"{info.first_name} {info.last_name}" if info.last_name else info.first_name
    username = f"@{info.username}" if info.username else "---"
    prof = None
    async for photo in event.client.get_chat_photos("me", limit=1):
        prof = await event.client.download_media(photo.file_id, event.client.PATH)
    if type == "info":
        text = client.getstrings(STRINGS)[type]
        text = text.format(info.id, name, username, about)
        await event.respond(text, file=prof)
        if prof:
            os.remove(prof)
        return await event.delete()
    infos = {
        "id": info.id,
        "name": name,
        "phone": "+" + str(info.phone_number or ""),
        "profile": prof,
        "username": username,
        "bio": about,
    }
    text = client.getstrings(STRINGS)[type]
    if type == "profile":
        if not prof:
            return await event.edit(client.getstrings(STRINGS)["notprof"])
        await event.respond(text, file=prof)
        await event.delete()
    else:
        result = infos[type]
        text = text.format(result)
        await event.edit(text)
    if prof and os.path.exists(prof):
        os.remove(prof)