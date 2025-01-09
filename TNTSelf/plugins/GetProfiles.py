from TNTSelf import client
from telethon import functions, types
import os

__INFO__ = {
    "Category": "Users",
    "Name": "Get Profiles",
    "Info": {
        "Help": "To Get Profile Photos Of Users!",
        "Commands": {
            "{CMD}GProfiles": {
                "Help": "To Get Profiles",
                "Getid": "You Must Reply To User Or Input UserID/UserName",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "not": "**{STR} The Profile Photos For** ( {} ) **Is Not Found!**",
    "caption": "**{STR} The Profile Photos For** ( {} ) **Is Sended!**"
}

@client.Command(command="GProfiles", userid=True)
async def getprofiles(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    info = await event.client.get_entity(event.userid)
    mention = client.functions.mention(info)
    photos = await event.client.get_profile_photos(event.userid)
    if not photos:
        return await event.edit(client.getstrings(STRINGS)["not"].format(mention))
    caption = client.getstrings(STRINGS)["caption"].format(mention)
    pphs = []
    videos = []
    for ph in photos:
        if ph.video_sizes:
            vname = event.client.PATH + str(ph.id) + ".mp4"
            await event.client.download_media(ph, vname)
            pphs.append(vname)
            videos.append(vname)
        else:
            pphs.append(ph)
    for phs in client.functions.chunks(pphs, 9):
        await event.respond(caption, file=phs)
    for vid in videos:
        os.remove(vid)
    await event.delete()