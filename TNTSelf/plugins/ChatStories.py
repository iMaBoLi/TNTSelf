from TNTSelf import client
from telethon import functions
import os

__INFO__ = {
    "Category": "Groups",
    "Name": "Chat Stories",
    "Info": {
        "Help": "To Get Stories Of Chats!",
        "Commands": {
            "{CMD}ChStories": {
                "Help": "To Get Stories",
                "Getid": "You Must Send In Chat Or Input ChatID/UserName",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "not": "**{STR} The Stories For {}** ( {} ) **Is Not Found!**",
    "sending": "**{STR} The Stories For {}** ( {} ) **Is Sending ...**",
    "caption": "**{STR} {} Story:** ( `{}` )",
    "sended": "**{STR} The Stories For {}** ( {} ) **Is Sended!**",
}

@client.Command(command="ChStories", chatid=True)
async def getchStories(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["user"]["all"])
    info = await event.client.get_entity(event.chatid)
    ctype = "Channel" if (hasattr(info, "broadcast") and info.broadcast) else "Group"
    mention = client.functions.mention(info)
    stories = await event.client(functions.stories.GetPeerStoriesRequest(peer=event.chatid))
    stories = stories.stories.stories
    if not stories:
        return await event.edit(client.getstrings(STRINGS)["not"].format(ctype, mention))
    await event.edit(client.getstrings(STRINGS)["sending"].format(ctype, mention))
    numstory = 1
    for story in stories:
        sfile = await event.client.download_media(story.media, event.client.PATH)
        caption = client.getstrings(STRINGS)["caption"].format(ctype, str(numstory))
        upfile = await event.client.fast.upload(sfile)
        await event.client.send_file(event.chat_id, upfile, caption=caption)        
        os.remove(sfile)
        numstory += 1
    await event.edit(client.getstrings(STRINGS)["sended"].format(ctype, mention))
