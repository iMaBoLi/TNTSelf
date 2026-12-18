from TNTSelf import client

__NAME__ = "Clean Between"
__INFO__ = {
    "Help": "To Clean Messages On Between Messages!",
    "Commands": {
        "{CMD}CleanB <Msg-Link-1> <Msg-Link-2>": {
            "Help": "To Clean Between Message",
            "Input": {
                "<Msg-Link-1>": "Message Link 1",
                "<Msg-Link-2>": "Message Link 2"
            }
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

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
    count = 0
    for start in range(0, len(messages), 100):
        try:
            count += int(await event.client.delete_messages(event.chat_id, messages[start:start + 100]) or 0)
        except Exception:
            pass
    await event.edit(client.getstrings(STRINGS)["delbetween"].format(count, firstm, lastm))