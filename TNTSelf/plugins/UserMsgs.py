from TNTSelf import client

__NAME__ = "User Msgs"
__INFO__ = {
    "Help": "To Count How Many Messages A User Sent In A Chat!",
    "Commands": {
        "{CMD}UMsgs": {
            "Help": "To Count A User's Messages In The Current Chat ( Looks At The Last 3000 Messages )",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

LIMIT = 3000
STRINGS = {
    "count": "**{STR} Messages Of** ( {} ) **In This Chat:** ( `{}` )\n**{STR} Checked Last:** ( `{}` ) **Messages**\n**{STR} Share:** ( `{}%` )",
    "private": "**{STR} This Command Works Only In Groups And Channels!**",
    "error": "**{STR} Could Not Count Messages:** `{}`",
}


@client.Command(command="UMsgs", userid=True)
async def usermsgs(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    if event.is_private:
        return await event.edit(strings["private"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    try:
        user = await event.client.get_users(event.userid)
        total = mine = 0
        async for message in event.client.get_chat_history(event.chat_id, limit=LIMIT):
            total += 1
            if message.from_user and message.from_user.id == user.id:
                mine += 1
    except Exception as exc:
        return await event.edit(strings["error"].format(str(exc)[:200]))
    percent = round(mine * 100 / total, 1) if total else 0
    await event.edit(strings["count"].format(client.functions.mention(user), mine, total, percent))
