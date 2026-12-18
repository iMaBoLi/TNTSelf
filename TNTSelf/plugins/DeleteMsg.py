from TNTSelf import client

__NAME__ = "Delete Msg"
__INFO__ = {
    "Help": "To Delete Message In Chats!",
    "Commands": {
        "{CMD}Del <Count>": {
            "Help": "To Delete Messages",
            "Input": {
                "<Count>": "Number Of Messages"
            }
        },
        "{CMD}Del <Num>": {
            "Help": "To Delete Messages Of User",
            "Input": {
                "<Num>": "Number Of Messages"
            },
            "Getid": "You Must Reply To User"
        },
        "{CMD}Del": {
            "Help": "To Delete Replied Message",
            "Reply": [
                "Message"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "chatdel": "**{STR} The** ( `{}` ) **Message In This Chat Was Deleted!**",
    "userdel": "**{STR} The** ( `{}` ) **Message From User** ( {} ) **In This Chat Was Deleted!**"
}

async def _collect(event, limit, from_user=None):
    """Collect up to ``limit`` recent message ids (skipping the command itself)."""
    ids = []
    async for message in event.client.get_chat_history(event.chat_id, limit=2000 if from_user else limit + 1):
        if message.id == event.id:
            continue
        if from_user and message.sender_id != from_user:
            continue
        ids.append(message.id)
        if len(ids) >= limit:
            break
    return ids


async def _delete(event, ids):
    count = 0
    for start in range(0, len(ids), 100):
        count += await event.client.delete_messages(event.chat_id, ids[start:start + 100]) or 0
    return count


@client.Command(command="Del ?(\\d*)?")
async def deletemsg(event):
    await event.edit(client.STRINGS["wait"])
    limit = event.pattern_match.group(1)
    if not limit:
        if event.is_reply:
            await event.reply_message.delete(revoke=True)
        return await event.delete(revoke=True)
    if event.is_reply:
        sender = event.reply_message.from_user or event.reply_message.sender_chat
        mention = client.functions.mention(sender)
        ids = await _collect(event, int(limit), from_user=event.reply_message.sender_id)
        count = await _delete(event, ids)
        await event.edit(client.getstrings(STRINGS)["userdel"].format(count, mention))
    else:
        ids = await _collect(event, int(limit))
        count = await _delete(event, ids)
        await event.edit(client.getstrings(STRINGS)["chatdel"].format(count))
