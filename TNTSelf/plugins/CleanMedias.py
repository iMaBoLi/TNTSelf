from TNTSelf import client
from pyrogram import enums

__NAME__ = "Clean Medias"
__INFO__ = {
    "Help": "To Clean Medias In Pvs!",
    "Commands": {
        "{CMD}Clean<Type>s": {
            "Help": "Clean Medias",
            "Input": {
                "<Type>": "Media Type"
            },
            "Vars": [
                "Photo",
                "Video",
                "Gif",
                "Voice",
                "Music",
                "File",
                "Contact",
                "Url"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "deleting": "**{STR} Deleting Messages Of** ( `{}` ) **Medias In This Chat ...**",
    "del": "**{STR} The** ( `{}` ) **Messages Of** ( `{}` ) **Medias Was Deleted!**",
}

@client.Command(command="Clean(Photo|Video|Gif|Voice|Music|File|Contact|Url)s")
async def cleanmedias(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_private:
        return await event.edit(client.STRINGS["only"]["Pv"])
    filter = event.pattern_match.group(1).title()
    F = enums.MessagesFilter
    filters = {
        "Photo": F.PHOTO,
        "Video": F.VIDEO,
        "Gif": F.ANIMATION,
        "Voice": F.VOICE_NOTE,
        "Music": F.AUDIO,
        "File": F.DOCUMENT,
        "Contact": F.CONTACT,
        "Url": F.URL,
    }
    addfilter = filters[filter]
    await event.edit(client.getstrings(STRINGS)["deleting"].format(filter))
    count = 0
    async for message in event.client.iter_messages(event.chat_id, filter=addfilter, limit=0):
        await message.delete()
        count += 1
    await event.edit(client.getstrings(STRINGS)["del"].format(count, filter))