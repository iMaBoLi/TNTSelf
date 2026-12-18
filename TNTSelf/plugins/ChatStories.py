from TNTSelf import client
import os

__NAME__ = "Chat Stories"
__INFO__ = {
    "Help": "To Get Stories Of Chats!",
    "Commands": {
        "{CMD}ChStories": {
            "Help": "To Get Stories",
            "Getid": "You Must Send In Chat Or Input ChatID/UserName"
        },
        "{CMD}ChPinStories": {
            "Help": "To Get Pinned Stories",
            "Getid": "You Must Send In Chat Or Input ChatID/UserName"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "not": "**{STR} The Stories For {}** ( {} ) **Is Not Found!**",
    "sending": "**{STR} The Stories For {}** ( {} ) **Is Sending ...**",
    "caption": "**{STR} Story:** ( `{}` )\n**{STR} {}:** ( {} )",
    "sended": "**{STR} The Stories For {}** ( {} ) **Is Sended!**",
    "notpin": "**{STR} The Pinned Stories For {}** ( {} ) **Is Not Found!**",
    "sendingpin": "**{STR} The Pinned Stories For {}** ( {} ) **Is Sending ...**",
    "captionpin": "**{STR} Pinned Story:** ( `{}` )\n**{STR} {}:** ( {} )",
    "sendedpin": "**{STR} The Pinned Stories For {}** ( {} ) **Is Sended!**",
}

@client.Command(command="ChStories", chatid=True)
async def getchStories(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["user"]["all"])
    info = await event.client.get_chat(event.chatid)
    ctype = "Channel" if str(info.type).endswith("CHANNEL") else "Group"
    mention = client.functions.mention(info)
    stories = [s async for s in event.client.get_chat_stories(event.chatid)]
    if not stories:
        return await event.edit(client.getstrings(STRINGS)["not"].format(ctype, mention))
    await event.edit(client.getstrings(STRINGS)["sending"].format(ctype, mention))
    numstory = 1
    for story in stories:
        sfile = await event.client.download_media(story, event.client.PATH)
        caption = client.getstrings(STRINGS)["caption"].format(str(numstory), ctype, mention)
        await event.client.send_file(event.chat_id, sfile, caption=caption)
        os.remove(sfile)
        numstory += 1
    await event.edit(client.getstrings(STRINGS)["sended"].format(ctype, mention))

@client.Command(command="ChPinStories", chatid=True)
async def getpinchStories(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid:
        return await event.edit(client.STRINGS["user"]["all"])
    info = await event.client.get_chat(event.chatid)
    ctype = "Channel" if str(info.type).endswith("CHANNEL") else "Group"
    mention = client.functions.mention(info)
    stories = [s async for s in event.client.get_pinned_stories(event.chatid, limit=100)]
    if not stories:
        return await event.edit(client.getstrings(STRINGS)["notpin"].format(ctype, mention))
    await event.edit(client.getstrings(STRINGS)["sendingpin"].format(ctype, mention))
    numstory = 1
    for story in stories:
        sfile = await event.client.download_media(story, event.client.PATH)
        caption = client.getstrings(STRINGS)["captionpin"].format(str(numstory), ctype, mention)
        await event.client.send_file(event.chat_id, sfile, caption=caption)
        os.remove(sfile)
        numstory += 1
    await event.edit(client.getstrings(STRINGS)["sendedpin"].format(ctype, mention))