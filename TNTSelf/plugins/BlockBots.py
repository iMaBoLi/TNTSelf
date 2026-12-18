from TNTSelf import client
from pyrogram import enums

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
    async for dialog in event.client.get_dialogs():
        if dialog.chat.type == enums.ChatType.BOT:
            bots.append(dialog.chat.id)
    if not bots:
        return await event.edit(client.getstrings(STRINGS)["not"])
    await event.edit(client.getstrings(STRINGS)["blocking"].format(len(bots)))
    for bot in bots:
        try:
            await event.client.delete_chat_history(bot, revoke=True)
        except Exception:
            pass
        await event.client.block_user(bot)
    await event.edit(client.getstrings(STRINGS)["blocked"].format(len(bots)))