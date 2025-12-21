from TNTSelf import client
from telethon import functions

__NAME__ = "Block Bots"
__INFO__ = {
    "Help": "To Block All Bots In Your Account!",
    "Commands": {
        "{CMD}BlockBots": {
            "Help": "To Block Bots"
        },
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "not": "**{STR} The Bots List In Your Account Is Empty!**",
    "blocking": "**{STR} Blocking** ( `{}` ) **Bots In Your Account ...**",
    "blocked": "**{STR} Successfuly Blocked** ( `{}` ) **Bots In Your Account!**",
}

@client.Command(command="BlockBots")
async def blockbots(event):
    await event.edit(client.STRINGS["wait"])
    bots = []
    async for dialog in event.client.iter_dialogs():
        if dialog.entity.to_dict()["_"] == "User":
            if dialog.entity.bot:
                botid = dialog.id
                bots.append(botid)
    if not bots:
        return await event.edit(client.getstrings(STRINGS)["not"])
    await event.edit(client.getstrings(STRINGS)["blocking"].format(len(bots)))
    for bot in bots:
        await event.client(functions.messages.DeleteChatRequest(chat_id=bot))
        await event.client(functions.contacts.BlockRequest(id=bot))
    await event.edit(client.getstrings(STRINGS)["blocked"].format(len(bots)))