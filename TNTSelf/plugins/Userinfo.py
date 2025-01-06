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
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "user": "**{STR} User Info:**\n\n**{STR} Mention:** ( {} )\n**{STR} ID:** ( `{}` )\n**{STR} First Name:** ( `{}` )\n**{STR} Last Name:** ( `{}` )\n**{STR} Username :** ( `{}` )\n**{STR} Birthday:** ( `{}` )\n**{STR} Location:** ( `{}` )\n**{STR} Contact:** ( `{}` )\n**{STR} Mutual Contact:** ( `{}` )\n**{STR} Status:** ( `{}` )\n**{STR} Common Chats:** ( `{}` )\n**{STR} Bio:** ( `{}` )",
}

@client.Command(command="UInfo", userid=True)
async def userinfo(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    ginfo = await event.client(functions.users.GetFullUserRequest(event.userid))
    info = ginfo.full_user
    uinfo = ginfo.users[0]
    contact = "✅" if uinfo.contact else "❌"
    mcontact = "✅" if uinfo.mutual_contact else "❌"
    status = uinfo.status.to_dict()["_"].replace("UserStatus", "") if uinfo.status else "---"
    username = f"@{uinfo.username}" if uinfo.username else "---"
    birthday = f"{info.birthday.year or '0000'}/{info.birthday.month}/{info.birthday.day}" if info.birthday else "---"
    location = info.business_location.address if info.business_location else "---"
    userinfo = client.getstrings(STRINGS)["user"].format(client.functions.mention(uinfo), uinfo.id, uinfo.first_name, (uinfo.last_name or "---"), username, birthday, location, contact, mcontact,status, info.common_chats_count, (info.about or "---"))
    await event.respond(userinfo, file=info.profile_photo)
    await event.delete()