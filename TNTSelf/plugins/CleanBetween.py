from TNTSelf import client

__INFO__ = {
    "Category": "Groups",
    "Name": "Clean Between",
    "Info": {
        "Help": "To Clean Messages On Between Messages!",
        "Commands": {
            "{CMD}CleanB <Msg-Link-1> <Msg-Link-2>": {
                "Help": "To Clean Between Message",
                "Input": {
                    "<Msg-Link-1>": "Message Link 1",
                    "<Msg-Link-2>": "Message Link 2",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "delbetween": "**{STR} The** ( `{}` ) **Message Between** ( `{}` - `{}` ) **In This Chat Was Deleted!**",
}

@client.Command(command=r"CleanB (https://t\.me/(?:c/\d+/|[\w]+/)(\d+)) (https://t\.me/(?:c/\d+/|[\w]+/)(\d+))")
async def cleanbetween(event):
    await event.edit(client.STRINGS["wait"])
    id1 = int(event.pattern_match.group(2))
    id2 = int(event.pattern_match.group(4))
    firstm, lastm = min(id1, id2), max(id1, id2)
    messages = [mid for mid in range(firstm, lastm)]
    dels = await event.client.delete_messages(event.chat_id, messages)
    count = dels[0].pts_count if dels else 0
    await event.edit(client.getstrings(STRINGS)["delbetween"].format(count, firstm, lastm))
    
@client.Command(command=r"CleanB2 (\d*)\-(\d*)", chatid=True)
async def cleanbetween(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["chat"]["all"])
    id1 = int(event.pattern_match.group(1))
    id2 = int(event.pattern_match.group(2))
    firstm, lastm = min(id1, id2), max(id1, id2)
    messages = [mid for mid in range(firstm, lastm)]
    dels = await event.client.delete_messages(event.chatid, messages)
    count = dels[0].pts_count if dels else 0
    await event.edit(client.getstrings(STRINGS)["delbetween"].format(count, firstm, lastm))