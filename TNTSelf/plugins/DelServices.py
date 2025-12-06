from TNTSelf import client
from telethon import functions, types

__NAME__ = "Delete Services"
__INFO__ = {
    "Help": "To Delete Service Messages In Chats!",
    "Commands": {
        "{CMD}DelServices": {
            "Help": "Delete Service Messages",
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "deleting": "**{STR} Deleting Service Messages In This Chat ...**",
    "del": "**{STR} The** ( `{}` ) **Of Service Messages Was Deleted!**",
}

@client.Command(command="DelServices")
async def delservices(event):
    await event.edit(client.STRINGS["wait"])
    await event.edit(client.getstrings(STRINGS)["deleting"])
    count = 0
    async for message in event.client.iter_messages(event.chat_id, filter=types.InputMessagesFilterEmpty, limit=999999999):
        await message.delete()
        count += 1
    await event.edit(client.getstrings(STRINGS)["del"].format(count))