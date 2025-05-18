from TNTSelf import client
from telethon import functions, types

__NAME__ = "Clean Blocks"
__INFO__ = {
    "Help": "To Clean Blocked Users!",
    "Commands": {
        "{CMD}CleanBlocks": {
            "Help": "To Clean Blocks"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "cleaning": "**{STR} Cleanning** ( `{}` ) **User Of Blocked Users ...**",
    "clean": "**{STR} The Number Of** ( `{}` ) **From** ( `{}` ) **Blocked Users Is Cleaned!**",
}

@client.Command(command="CleanBlocks")
async def cleanblocks(event):
    await event.edit(client.STRINGS["wait"])
    blocks = await event.client(functions.contacts.GetBlockedRequest(offset=0, limit=100))
    blocks = blocks.users
    await event.edit(client.getstrings(STRINGS)["cleaning"].format(len(blocks)))
    count = 0
    for user in blocks:
        unblock = await event.client(functions.contacts.UnblockRequest(id=user.id))
        if unblock:
            count += 1
    await event.edit(client.getstrings(STRINGS)["clean"].format(count, len(blocks)))