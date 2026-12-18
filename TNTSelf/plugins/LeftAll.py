from TNTSelf import client
from pyrogram import enums

__NAME__ = "Left"
__INFO__ = {
    "Help": "To Left From All Channels or Groups!",
    "Commands": {
        "{CMD}LeftChs": {
            "Help": "To Left Channels"
        },
        "{CMD}LeftGps": {
            "Help": "To Left Groups"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "not": "**{STR} The {} List In Your Account Is Empty!**",
    "lefting": "**{STR} Lefting From** ( `{}` ) **{} In Your Account ...**",
    "left": "**{STR} Successfuly Lefted From** ( `{}` ) **{} In Your Account!**",
}

@client.Command(command="Left(Chs|Gps)")
async def leftall(event):
    await event.edit(client.STRINGS["wait"])
    type = event.pattern_match.group(1).upper()
    chats = []
    names = {"CHS": "Channel", "GPS": "Group"}
    groups = (enums.ChatType.GROUP, enums.ChatType.SUPERGROUP)
    async for dialog in event.client.get_dialogs():
        chat = dialog.chat
        if type == "CHS" and chat.type == enums.ChatType.CHANNEL:
            chats.append(chat.id)
        elif type == "GPS" and chat.type in groups:
            chats.append(chat.id)
    if not chats:
        return await event.edit(client.getstrings(STRINGS)["not"].format(names[type]))
    await event.edit(client.getstrings(STRINGS)["lefting"].format(len(chats), names[type]))
    for chat in chats:
        try:
            await event.client.leave_chat(chat)
        except Exception:
            pass
    await event.edit(client.getstrings(STRINGS)["left"].format(len(chats), names[type]))