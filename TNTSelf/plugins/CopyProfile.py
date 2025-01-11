from TNTSelf import client
from telethon import functions, types
import os

__INFO__ = {
    "Category": "Users",
    "Name": "Copy Profile",
    "Info": {
        "Help": "To Copy Profile Info Of Users!",
        "Commands": {
            "{CMD}CopyProfile": {
                "Help": "To Copy Profile",
                "Getid": "You Must Reply To User Or Input UserID/UserName",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "copying": "**{STR} The Profile Info For** ( {} ) **Is Copying ...**",
    "copy": "**{STR} The Profile Info For** ( {} ) **Is Copied!**"
}

@client.Command(command="CopyProfile", userid=True)
async def copyprofile(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid:
        return await event.edit(client.STRINGS["user"]["all"])
    info = await event.client(functions.users.GetFullUserRequest(event.userid))
    uinfo = info.users[0]
    fullinfo = info.full_user
    mention = client.functions.mention(uinfo)
    await event.edit(client.getstrings(STRINGS)["copying"].format(mention))
    fname = uinfo.first_name
    lname = uinfo.last_name or ""
    bio = fullinfo.about or ""
    await event.client(functions.account.UpdateProfileRequest(first_name=fname, last_name=lname, about=bio))
    profile = fullinfo.profile_photo
    if profile:
        if profile.video_sizes:
            vname = event.client.PATH + str(profile.id) + ".mp4"
            video = await event.client.download_media(profile, vname)
            upprof = await event.client.upload_file(video)
            await event.client(functions.photos.UploadProfilePhotoRequest(video=upprof))
            os.remove(vname)
        else:
            photo = await event.client.download_media(profile)
            upprof = await event.client.upload_file(photo)
            await event.client(functions.photos.UploadProfilePhotoRequest(file=upprof))
            os.remove(photo)
    await event.edit(client.getstrings(STRINGS)["copy"].format(mention))