from TNTSelf import client
from telethon import functions, types

__INFO__ = {
    "Category": "Users",
    "Name": "User Info",
    "Info": {
        "Help": "To Get Information Of Users!",
        "Commands": {
            "{CMD}UInfo": {
                "Help": "To Get User Info",
                "Getid": "You Must Reply To User Or Input UserID/UserName",
            },
            "{CMD}UID": {
                "Help": "To Get User ID",
                "Getid": "You Must Reply To User Or Input UserID/UserName",
            },
            "{CMD}UProfile": {
                "Help": "To Get User Profile",
                "Getid": "You Must Reply To User Or Input UserID/UserName",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "info": "**{STR} User Info:**\n\n**{STR} Mention:** ( {} )\n**{STR} ID:** ( `{}` )\n**{STR} First Name:** ( `{}` )\n**{STR} Last Name:** ( `{}` )\n**{STR} Username :** ( `{}` )\n**{STR} Birthday:** ( `{}` )\n**{STR} Location:** ( `{}` )\n**{STR} Status:** ( `{}` )\n**{STR} Common Chats:** ( `{}` )\n**{STR} Bio:** ( `{}` )",
    "id": "**{STR} User ID:** ( `{}` )",
    "notprof": "**{STR} User Profile Photos iS Empty!**",
    "profile": "**{STR} User Profile Picture!**",
}

@client.Command(command="U(iNfo|iD|Profile)", userid=True)
async def userinfo(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    type = event.pattern_match.group(1).lower()
    ginfo = await event.client(functions.users.GetFullUserRequest(event.userid))
    info = ginfo.full_user
    uinfo = ginfo.users[0]
    name = f"{uinfo.first_name} {uinfo.last_name}" if uinfo.last_name else uinfo.first_name
    username = f"@{uinfo.username}" if uinfo.username else "---"
    status = uinfo.status.to_dict()["_"].replace("UserStatus", "") if uinfo.status else "---"
    birthday = f"{info.birthday.year or '0000'}/{info.birthday.month}/{info.birthday.day}" if info.birthday else "---"
    location = info.business_location.address if info.business_location else "---"
    text = client.getstrings(STRINGS)[type]
    if type == "info":
        userinfo = text.format(client.functions.mention(uinfo), uinfo.id, uinfo.first_name, (uinfo.last_name or "---"), username, birthday, location,status, info.common_chats_count, (info.about or "---"))
        await event.respond(userinfo, file=info.profile_photo)
        await event.delete()
    elif type == "profile":
        if not info.profile_photo:
            return await event.edit(client.getstrings(STRINGS)["notprof"])
        await event.respond(text, file=info.profile_photo)
        await event.delete()
    elif type == "id":
        text = text.format(uinfo.id)
        await event.edit(text)