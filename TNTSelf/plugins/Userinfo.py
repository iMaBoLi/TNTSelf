from TNTSelf import client

__NAME__ = "User Info"
__INFO__ = {
    "Help": "To Get Information Of Users!",
    "Commands": {
        "{CMD}UInfo": {
            "Help": "To Get User Info",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        },
        "{CMD}UID": {
            "Help": "To Get User ID",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        },
        "{CMD}UProfile": {
            "Help": "To Get User Profile",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "info": "**{STR} User Info:**\n\n**{STR} Mention:** ( {} )\n**{STR} ID:** ( `{}` )\n**{STR} First Name:** ( `{}` )\n**{STR} Last Name:** ( `{}` )\n**{STR} Username :** ( `{}` )\n**{STR} Birthday:** ( `{}` )\n**{STR} Location:** ( `{}` )\n**{STR} Status:** ( `{}` )\n**{STR} Common Chats:** ( `{}` )\n**{STR} Bio:** ( `{}` )",
    "id": "**{STR} User ID:** ( `{}` )",
    "notprof": "**{STR} User Profile Photos IS Empty!**",
    "profile": "**{STR} User Profile Picture!**",
}

@client.Command(command="U(iNfo|iD|Profile)", userid=True)
async def userinfo(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    type = event.pattern_match.group(1).lower()
    uinfo = await event.client.get_users(event.userid)
    try:
        info = await event.client.get_chat(event.userid)
    except Exception:
        info = None
    name = f"{uinfo.first_name} {uinfo.last_name}" if uinfo.last_name else uinfo.first_name
    username = f"@{uinfo.username}" if uinfo.username else "---"
    status = uinfo.status.name.title() if uinfo.status else "---"
    birthday = getattr(info, "birthday", None)
    birthday = f"{birthday.year or '0000'}/{birthday.month}/{birthday.day}" if birthday else "---"
    business = getattr(info, "business_info", None) or getattr(info, "business_location", None)
    location = getattr(getattr(business, "location", business), "address", None) or "---"
    try:
        common = len(await event.client.get_common_chats(event.userid))
    except Exception:
        common = 0
    photo = getattr(info, "photo", None)
    text = client.getstrings(STRINGS)[type]

    async def send_photo(caption):
        stream = await event.client.download_media(photo.big_file_id, in_memory=True)
        stream.name = "profile.jpg"
        await event.client.send_photo(event.chat_id, stream, caption=caption)

    if type == "info":
        userinfo = text.format(client.functions.mention(uinfo), uinfo.id, uinfo.first_name, (uinfo.last_name or "---"), username, birthday, location, status, common, (getattr(info, "bio", None) or "---"))
        if photo:
            await send_photo(userinfo)
        else:
            await event.respond(userinfo)
        await event.delete()
    elif type == "profile":
        if not photo:
            return await event.edit(client.getstrings(STRINGS)["notprof"])
        await send_photo(text)
        await event.delete()
    elif type == "id":
        await event.edit(text.format(uinfo.id))
