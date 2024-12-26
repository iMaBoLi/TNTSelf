from TNTSelf import client
from telethon import functions, types

__INFO__ = {
    "Category": "Account",
    "Name": "Del Profiles",
    "Info": {
        "Help": "To Delete Profile Phots!",
        "Commands": {
            "{CMD}DelProfile": {
                "Help": "Delete First Profile",
            },
            "{CMD}DelProfile <Num>": {
                "Help": "Delete Inputed Number Profile",
                "Input": {
                    "<Num>": "Input Number Profile",
                },
            },
            "{CMD}DelProfile -<Count>": {
                "Help": "Delete Numbers Of Profiles As Required",
                "Input": {
                    "<Count>": "Number Of Profiles",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

__INFO__ = {
    "Category": "Account",
    "Name": "Clean Profiles",
    "Info": {
        "Help": "To Clean Your Profile Photos!",
        "Commands": {
            "{CMD}CleanProfiles": {
                "Help": "Clean Profiles!",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "not": "**{STR} The Profile Photos Is Not Found!**",
    "last": "**{STR} The Last Profile Photo Has Been Deleted!**",
    "count": "**{STR} The** ( `{}` ) **Of Your Profile Photos Has Been Deleted!**",
    "nota": "**{STR} This Profile Photo Is Not Available!**",
    "one": "**{STR} The Profile Photo** ( `{}` ) **Has Been Deleted!**",
    "nota": "**{STR} The All Profile Photos Is Cleaned!**",
}

@client.Command(command="DelProfile ?((\\-)?\\d*)?")
async def delprofiles(event):
    await event.edit(client.STRINGS["wait"])
    pphoto = await event.client.get_profile_photos("me")
    if not pphoto:
        return await event.edit(client.getstrings(STRINGS)["not"])
    prof = event.pattern_match.group(1)
    if not prof:
        pphoto = pphoto[0]
        await event.client(functions.photos.DeletePhotosRequest(id=[types.InputPhoto(id=pphoto.id, access_hash=pphoto.access_hash, file_reference=pphoto.file_reference)]))
        await event.edit(client.getstrings(STRINGS)["last"])
    elif str(prof).startswith("-"):
        prof = prof.replace("-", "")
        if int(prof) > len(pphoto):
            prof = len(pphoto)
        for con in range(0, int(prof)):
            profs = pphoto[con]
            await event.client(functions.photos.DeletePhotosRequest(id=[types.InputPhoto(id=profs.id, access_hash=profs.access_hash, file_reference=profs.file_reference)]))
        await event.edit(client.getstrings(STRINGS)["count"].format(prof))
    else:        
        if int(prof) > len(pphoto):
            return await event.edit(client.getstrings(STRINGS)["nota"])
        pphoto = pphoto[int(prof)-1]
        await event.client(functions.photos.DeletePhotosRequest(id=[types.InputPhoto(id=pphoto.id, access_hash=pphoto.access_hash, file_reference=pphoto.file_reference)]))
        await event.edit(client.getstrings(STRINGS)["one"].format(prof))

@client.Command(command="CleanProfiles")
async def cleanprofiles(event):
    await event.edit(client.STRINGS["wait"])
    pphotos = await event.client.get_profile_photos("me")
    if not pphotos:
        return await event.edit(client.getstrings(STRINGS)["not"])
    for pphoto in pphotos:
        await event.client(functions.photos.DeletePhotosRequest(id=[types.InputPhoto(id=pphoto.id, access_hash=pphoto.access_hash, file_reference=pphoto.file_reference)]))
    await event.edit(client.getstrings(STRINGS)["clean"])