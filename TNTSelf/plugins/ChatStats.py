from TNTSelf import client
from telethon import functions, types
from datetime import datetime
import matplotlib.pyplot as plt
import os

__INFO__ = {
    "Category": "Groups",
    "Name": "Stats",
    "Info": {
        "Help": "To Get Today Chat Messages Stats!",
        "Commands": {
            "{CMD}CStats": {
                "Help": "Get Chat Stats",
                "Getid": "You Must Send In Chat Or Input ChatID/UserName",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "stats": """
**{STR} {} Stats:** ( {} )\n
**  • All Messages:** ( `{}` )
**  • Today Messages:** ( `{}` )
**  • My Messages:** ( `{}` )\n
**  • Service Messages:** ( `{}` )\n
**  • Medias:** ( `{}` )
**      - Photo:** ( `{}` )
**      - Video:** ( `{}` )
**      - File:** ( `{}` )
**      - Music:** ( `{}` )
**      - Voice:** ( `{}` )
**      - Gif:** ( `{}` )
**      - Sticker:** ( `{}` )\n
**  • Reactions:** ( `{}` )
{}
**  • Users:**
{}
    """,
}

@client.Command(command="CStats", chatid=True)
async def chatstats(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["chat"]["all"])
    cinfo = await event.client.get_entity(event.chatid)
    ctype = "Channel" if (hasattr(cinfo, "broadcast") and cinfo.broadcast) else "Group"
    cmention = client.functions.mention(cinfo, custom=cinfo.title)
    mymsgs, messages, services, medias, photos, videos, files, musics, voices, gifs, stickers = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    users = {}
    reactcount = 0
    reactions = {}
    nowday = datetime.now().day
    async for message in event.client.iter_messages(event.chatid):
        mesday = message.date.day
        if mesday < nowday: break
        messages += 1
        if message.out:
            mymsgs += 1
        if message.sender_id not in users:
            users[message.sender_id] = 0
            mescount = 0
        else:
            mescount = users[message.sender_id]
        mescount += 1
        users[message.sender_id] = mescount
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
            for react in message.reactions.results:
                if not isinstance(react.reaction, types.ReactionEmoji): break
                emoji = react.reaction.emoticon
                count = react.count
                reactcount += count
                if emoji not in reactions:
                    reactions[emoji] = 0
                    cemoji = 0
                else:
                    cemoji = reactions[emoji]
                nemoji = cemoji + count
                reactions[emoji] = nemoji
    sortusers = dict(sorted(users.items(), key=lambda item: item[1], reverse=True))
    recusers = ""
    top_users = []
    for i, user in enumerate(sortusers):
        info = await event.client.get_entity(user)
        info.count = sortusers[user]
        top_users.append(info)
        mention = client.functions.mention(info)
        recusers += f"**       >** {mention} - ( `{sortusers[user]}` )\n"
        if i >= 4: break
    sortreacts = dict(sorted(reactions.items(), key=lambda item: item[1], reverse=True))
    recreacts = ""
    for i, rect in enumerate(sortreacts):
        recreacts += f"**       >** `{rect}` - ( `{sortreacts[rect]}` )\n"
        if i >= 4: break
    caption = client.getstrings(STRINGS)["stats"].format(
        ctype,
        cmention,
        messages,
        mymsgs,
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
        recusers,
    )
    top_users = list(sortusers.items())[:5]
    user_names = [(user.username if user.username else (user.first_name + " - " + user.id)) for user in top_users]
    user_message_counts = [user.count for user in top_users]
    plt.figure(figsize=(10, 5))
    plt.bar(user_names, user_message_counts, color="blue")
    plt.xlabel("Users")
    plt.ylabel("Message Count")
    plt.title("- Top 5 Users by Message Count -")
    plt.grid(True)
    sfile = event.client.PATH + str(event.chat_id) + "TOPUSERS.png"
    plt.savefig(sfile)
    plt.close()
    await event.client.send_file(event.chat_id, sfile, caption=caption)
    await event.delete()
    os.remove(sfile)