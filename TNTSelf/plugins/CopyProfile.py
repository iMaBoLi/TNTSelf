from TNTSelf import client
import os

__NAME__ = "Copy Profile"
__INFO__ = {
    "Help": "To Copy Profile Info Of Users!",
    "Commands": {
        "{CMD}CopyProfile": {
            "Help": "To Copy Profile",
            "Getid": "You Must Reply To User Or Input UserID/UserName"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "copying": "**{STR} The Profile Info For** ( {} ) **Is Copying ...**",
    "copy": "**{STR} The Profile Info For** ( {} ) **Is Copied!**"
}

@client.Command(command="CopyProfile", userid=True)
async def copyprofile(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    uinfo = await event.client.get_users(event.userid)
    fullinfo = await event.client.get_chat(event.userid)
    mention = client.functions.mention(uinfo)
    await event.edit(client.getstrings(STRINGS)["copying"].format(mention))
    fname = uinfo.first_name
    lname = uinfo.last_name or ""
    bio = fullinfo.bio or ""
    await event.client.update_profile(first_name=fname, last_name=lname, bio=bio)
    profile = None
    async for profile in event.client.get_chat_photos(event.userid, limit=1):
        break
    if profile:
        path = await event.client.download_media(profile.file_id)
        if path:
            if str(path).lower().endswith((".mp4", ".mov")):
                await event.client.set_profile_photo(video=path)
            else:
                await event.client.set_profile_photo(photo=path)
            os.remove(path)
    await event.edit(client.getstrings(STRINGS)["copy"].format(mention))