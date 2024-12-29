from TNTSelf import client
from telethon import functions, types

__INFO__ = {
    "Category": "Groups",
    "Name": "Stats",
    "Info": {
        "Help": "To Get Today Chat Messages Stats!",
        "Commands": {
            "{CMD}CStats <Limit>": {
                "Help": "Get Chat Stats",
                "Input": {
                    "<Limit>": "Limit Of Messages",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "stats": """
**{STR} Group Stats:** ( `{}` )\n
**  • Messages:** ( `{}` )
**  • Service:** ( `{}` )
**  • Medias:** ( `{}` )
**      - Photo:** ( `{}` )
**      - Video:** ( `{}` )
**      - File:** ( `{}` )
**      - Music:** ( `{}` )
**      - Voice:** ( `{}` )
**      - Gif:** ( `{}` )
**      - Sticker:** ( `{}` )
**  • Reactions:** ( `{}` )
{}
    """,
}

@client.Command(command="CStats (\\d*)")
async def chatstats(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_group and not event.is_ch:
        return await event.edit(client.STRINGS["only"]["GrCh"])
    limit = int(event.pattern_match.group(1))
    messages, services, medias, photos, videos, files, musics, voices, gifs, stickers = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    reactcount = 0
    async for message in event.client.iter_messages(event.chat_id, limit=limit):
        messages += 1
        if isinstance(message, types.MessageService):
            services += 1
            continue
        if message.media:
            medias += 1
            mtype = message.mediatype()
            if mtype and "Photo" in mtype:
                photos += 1
            if mtype and "Video" in mtype:
                videos += 1
            if mtype and "File" in mtype:
                files += 1
            if mtype and mtype == "Music":
                musics += 1
            if mtype and mtype == "Voice":
                voices += 1
            if mtype and mtype == "Gif":
                gifs += 1
            if mtype and "Sticker" in mtype:
                stickers += 1
        if message.reactions:
            reactions = {}
            for react in message.reactions.results:
                emoji = react.reaction.emoticon
                count = react.count
                reactcount += count
                if emoji not in reactions:
                    reactions.update({emoji: 0})
                    cemoji = 0
                else:
                    cemoji = reactions[emoji]
                nemoji = cemoji + count
                reactions.update({emoji: nemoji})
            recreacts = ""
            sortreacts = dict(sorted(reactions.items(), key=lambda item: item[1], reverse=True))
            for rect in sortreacts:
                recreacts += f"**       >** `{rect}` - `{sortreacts[rect]}`\n"
    text = client.getstrings(STRINGS)["stats"].format(
        event.chat.title,
        messages,
        services,
        medias,
        photos,
        videos,
        files,
        musics,
        voices,
        gifs,
        stickers,
        reactcount,
        recreacts,
    )
    await event.edit(text)
    await event.reply(str(reactions))