from TNTSelf import client
from pyrogram import enums

__NAME__ = "Clean Medias"
__INFO__ = {
    "Help": "Clean Media, Links And System Messages From A Chat.",
    "Commands": {
        "{CMD}Clean<Type>s": {
            "Help": "Clean One Media Type",
            "Input": {"<Type>": "Media Type"},
            "Vars": ["Photo", "Video", "Gif", "Voice", "Music", "File", "Contact", "Url", "Sticker", "System"],
        },
        "{CMD}CleanAll": {
            "Help": "Clean Every Media, Link And System Message In This Chat",
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "deleting": "**{STR} Deleting** ( `{}` ) **Messages In This Chat ...**",
    "del": "**{STR} Deleted** ( `{}` ) **Messages Of Type** ( `{}` ).",
    "all": "**{STR} Cleaning All Media, Links And System Messages In This Chat ...**",
    "all_done": "**{STR} Deleted** ( `{}` ) **Messages In Total.**",
}

FILTERS = {
    "Photo": enums.MessagesFilter.PHOTO,
    "Video": enums.MessagesFilter.VIDEO,
    "Gif": enums.MessagesFilter.ANIMATION,
    "Voice": enums.MessagesFilter.VOICE_NOTE,
    "Music": enums.MessagesFilter.AUDIO,
    "File": enums.MessagesFilter.DOCUMENT,
    "Contact": enums.MessagesFilter.CONTACT,
    "Url": enums.MessagesFilter.URL,
    "Sticker": enums.MessagesFilter.DOCUMENT,
    "System": enums.MessagesFilter.CHAT_PHOTO,
}

ALL_TYPES = ["Photo", "Video", "Gif", "Voice", "Music", "File", "Contact", "Url", "Sticker", "System"]


def _wanted(filter_name, message):
    """Stickers are documents in Pyrogram filters, so narrow them manually."""
    sticker = getattr(message, "sticker", None) is not None
    if filter_name == "Sticker":
        return sticker
    if filter_name == "File":
        return getattr(message, "document", None) is not None and not sticker
    return True


@client.Command(command="Clean(Photo|Video|Gif|Voice|Music|File|Contact|Url|Sticker|System)s")
async def cleanmedias(event):
    await event.edit(client.STRINGS["wait"])
    filter_name = event.pattern_match.group(1).title()
    addfilter = FILTERS[filter_name]
    await event.edit(client.getstrings(STRINGS)["deleting"].format(filter_name))
    count = 0
    async for message in event.client.iter_messages(event.chat_id, filter=addfilter, limit=0):
        if not _wanted(filter_name, message):
            continue
        try:
            await message.delete()
            count += 1
        except Exception:
            pass
    await event.edit(client.getstrings(STRINGS)["del"].format(count, filter_name))


@client.Command(command="CleanAll")
async def cleanall(event):
    await event.edit(client.STRINGS["wait"])
    await event.edit(client.getstrings(STRINGS)["all"])
    total = 0
    for name in ALL_TYPES:
        addfilter = FILTERS[name]
        async for message in event.client.iter_messages(event.chat_id, filter=addfilter, limit=0):
            if not _wanted(name, message):
                continue
            try:
                await message.delete()
                total += 1
            except Exception:
                pass
    # also sweep service/system messages by id range is not possible; rely on filters above
    await event.edit(client.getstrings(STRINGS)["all_done"].format(total))
