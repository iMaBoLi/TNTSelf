from TNTSelf import client
from telethon import functions, types

__NAME__ = "Global Search"
__INFO__ = {
    "Help": "To Search On Messages In All Chats!",
    "Commands": {
        "{CMD}SG<Type> <Text>": {
            "Help": "Search On Messages",
            "Input": {
                "<Type>": "Message Type For Search",
                "<Text>": "Text For Search Or Empty"
            },
            "Vars": [
                "All",
                "Photo",
                "Video",
                "Gif",
                "Voice",
                "Music",
                "File",
                "Url"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "result": "**{STR} Global Search Result Messages For Text:** ( `{}` )\n{STR} **Filter:** ( `{}` )\n\n",
    "click": "{STR} Click Here!",
    "notres": "**{STR} No Results Found For Text:** ( `{}` )\n**{STR} Filter:** ( `{}` )"
}

@client.Command(command="SG(All|Photo|Video|Gif|Voice|Music|File|Url) ?(.*)?")
async def globalsearcher(event):
    await event.edit(client.STRINGS["wait"])
    query = str(event.pattern_match.group(2) or "")
    filters = {
        "All": None,
        "Photo": types.InputMessagesFilterPhotos,
        "Video": types.InputMessagesFilterVideo,
        "Gif": types.InputMessagesFilterGif,
        "Voice": types.InputMessagesFilterVoice,
        "Music": types.InputMessagesFilterMusic,
        "File": types.InputMessagesFilterDocument,
        "Url": types.InputMessagesFilterUrl,
    }
    filter = event.pattern_match.group(1).title()
    addfilter = filters[filter]
    text = client.getstrings(STRINGS)["result"].format((query or "---"), filter)
    count = 1
    async for message in event.client.iter_messages(entity=None, search=query, filter=addfilter, limit=40):
        if message.is_private:
            link = client.functions.mention(message.chat)
        else:
            link = await event.client(functions.channels.ExportMessageLinkRequest(channel=message.chat_id, id=message.id, thread=True))
            click = client.getstrings(STRINGS)["click"]
            link = f"[{click}]({link.link})"
        text += f"**{count} -** {link}\n"
        count += 1
    if count < 2:
        text = client.getstrings(STRINGS)["notres"].format((query or "---"), filter)
    await event.edit(text)
    
