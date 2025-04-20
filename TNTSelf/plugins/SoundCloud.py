from TNTSelf import client
from telethon import types
from soundcloud import SoundCloud
from datetime import datetime, timezone
import requests
import os

__INFO__ = {
    "Category": "Usage",
    "Name": "Soundcloudgram",
    "Info": {
        "Help": "To Manage And Download SoundCloud Medias!",
        "Commands": {
            "{CMD}SetSCKey <Key>": {
                "Help": "To Set SoundCloud AuthKey",
                "Input": {
                    "<Key>": "AuthKey Of Account",
                },
            },
            "{CMD}SCSearch <query>": {
                "Help": "To Search Tracks",
                "Input": {
                    "<query>": "Query For Search",
                },
            },
            "{CMD}SCTrack <trackid>": {
                "Help": "To Get Track Info",
                "Input": {
                    "<trackid>": "ID For Track",
                },
            },
            "{CMD}SCUser <trackid>": {
                "Help": "To Get Track Info",
                "Input": {
                    "<trackid>": "ID For Track",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "invkey": "**{STR} The SoundCloud Auth Key** ( `{}` ) **Is Invalid!**",
    "setkey": "**{STR} The SoundCloud Auth Key** ( `{}` ) **Has Been Saved!**",
    "nokey": "**{STR} The SoundCloud Auth Key Is Not Saved!**",
    "notsearch": "**{STR} The SoundCloud Search For Query** ( `{}` ) **Is Not Founded!**",
    "searchinfo": "**{STR} Title:** ( `{}` )\n\n**{STR} Track ID:** ( `{}` )\n**{STR} Genre:** ( `{}` )\n**{STR} Label:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n**{STR} Uploader:** ( `{}` - `{}` )\n\n**[{STR} Get Track Info!]({})**\n**[{STR} Get User Info !]({})**",
    "searchresults": "**{STR} The SoundCloud Tracks For Query** ( `{}` ) **Is Sended!**",
    "nottrack": "**{STR} The SoundCloud Track ID** ( `{}` ) **Is Not Founded!**",
    "trackinfo": "**{STR} Title:** ( `{}` )\n\n**{STR} Track ID:** ( `{}` )\n**{STR} Genre:** ( `{}` )\n**{STR} Label:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n**{STR} Uploader:** ( `{}` - `{}` )\n**{STR} Link:** ( {} )\n\n**{STR} Description:** ( `{}` )",
    "notuser": "**{STR} The SoundCloud User** ( `{}` ) **Is Not Founded!**",
    "userinfo": "**{STR} Full Name:** ( `{}` )\n\n**{STR} User ID:** ( `{}` )\n**{STR} Tracks:** ( `{}` )\n**{STR} PlayLists:** ( `{}` )\n**{STR} Followers:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Link:** ( {} )\n\n**{STR} Description:** ( `{}` )",
}

@client.Command(command="SetSCKey (.*)")
async def soundcloudkey(event):
    await event.edit(client.STRINGS["wait"])
    authkey = event.pattern_match.group(1)
    try:
        SOUNDCLOUD = SoundCloud(auth_token=authkey)
    except:
        return await event.edit(client.getstrings(STRINGS)["invkey"].format(authkey))
    event.client.DB.set_key("SOUNDCLOUD_KEY", authkey)
    await event.edit(client.getstrings(STRINGS)["setkey"].format(authkey))
    
@client.Command(command="SCSearch (.*)")
async def searchsound(event):
    await event.edit(client.STRINGS["wait"])
    query = str(event.pattern_match.group(1))
    authkey = event.client.DB.get_key("SOUNDCLOUD_KEY")
    if not authkey:
        return await event.edit(client.getstrings(STRINGS)["nokey"])
    try:
        SOUNDCLOUD = SoundCloud(auth_token=authkey)
    except:
        return await event.edit(client.getstrings(STRINGS)["invkey"].format(authkey))
    if not SOUNDCLOUD.is_auth_token_valid() or not SOUNDCLOUD.is_auth_token_valid():
        return await event.edit(client.getstrings(STRINGS)["invkey"].format(authkey))
    results = SOUNDCLOUD.search_tracks(query)
    if not results:
        return await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))
    medias = []
    for result in results:
        trackid = result.id
        sharetrack = f"http://t.me/share/text?text={client.CMD}SCTrack+{trackid}"
        shareuser = f"http://t.me/share/text?text={client.CMD}SCUser+{result.user.id}"
        caption = client.getstrings(STRINGS)["searchinfo"].format(result.title, trackid, (result.genre or "-"), (result.label_name or "-"), result.likes_count, client.functions.convert_time(result.duration), result.user.full_name, result.user.id, sharetrack, shareuser)
        image_url = result.artwork_url
        if not image_url: continue
        image_path = event.client.PATH + f"SOUND_{trackid}.jpg"
        await client.functions.download_file(image_url, image_path)
        medias.append({"image": image_path, "caption": caption})
        if len(medias) >= 9: break
    if medias:
        photos = [img["image"] for img in medias]
        messages = await event.client.send_file(event.chat_id, photos)
        for i, msg in enumerate(messages):
            caption = medias[i]["caption"]
            await msg.edit(caption)
            os.remove(medias[i]["image"])
        await messages[0].reply(client.getstrings(STRINGS)["searchresults"].format(query))
        await event.delete()
    else:
        return await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))
        
@client.Command(command="SCTrack (.*)")
async def getsound(event):
    await event.edit(client.STRINGS["wait"])
    trackid = int(event.pattern_match.group(1))
    authkey = event.client.DB.get_key("SOUNDCLOUD_KEY")
    if not authkey:
        return await event.edit(client.getstrings(STRINGS)["nokey"])
    try:
        SOUNDCLOUD = SoundCloud(auth_token=authkey)
    except:
        return await event.edit(client.getstrings(STRINGS)["invkey"].format(authkey))
    if not SOUNDCLOUD.is_auth_token_valid() or not SOUNDCLOUD.is_auth_token_valid():
        return await event.edit(client.getstrings(STRINGS)["invkey"].format(authkey))
    track = SOUNDCLOUD.get_track(trackid)
    if not track:
        return await event.edit(client.getstrings(STRINGS)["nottrack"].format(trackid))
    trackid = track.id
    caption = client.getstrings(STRINGS)["trackinfo"].format(track.title, trackid, (track.genre or "-"), (track.label_name or "-"), track.likes_count, client.functions.convert_time(track.duration), track.user.full_name, track.user.id, track.permalink_url, track.description)
    image_url = track.artwork_url
    image_path = event.client.PATH + f"SOUND_{trackid}.jpg"
    await client.functions.download_file(image_url, image_path)
    await event.client.send_file(event.chat_id, image_path, caption=caption)
    os.remove(image_path)
    await event.delete()
    
@client.Command(command="SCUser (.*)")
async def getscuser(event):
    await event.edit(client.STRINGS["wait"])
    user = event.pattern_match.group(1)
    authkey = event.client.DB.get_key("SOUNDCLOUD_KEY")
    if not authkey:
        return await event.edit(client.getstrings(STRINGS)["nokey"])
    try:
        SOUNDCLOUD = SoundCloud(auth_token=authkey)
    except:
        return await event.edit(client.getstrings(STRINGS)["invkey"].format(authkey))
    if not SOUNDCLOUD.is_auth_token_valid() or not SOUNDCLOUD.is_auth_token_valid():
        return await event.edit(client.getstrings(STRINGS)["invkey"].format(authkey))
    if user.isdigit():
        userinfo = SOUNDCLOUD.get_user(int(user))
    else:
        userinfo = SOUNDCLOUD.get_user_by_username(user)
    if not userinfo:
        return await event.edit(client.getstrings(STRINGS)["notuser"].format(user))
    caption = client.getstrings(STRINGS)["userinfo"].format(userinfo.full_name, userinfo.id, userinfo.track_count, userinfo.playlist_count, userinfo.followers_count, userinfo.likes_count, userinfo.permalink_url, (userinfo.description or "-"))
    image_url = userinfo.avatar_url
    image_path = event.client.PATH + f"SOUNDUSER_{userinfo.id}.jpg"
    await client.functions.download_file(image_url, image_path)
    await event.client.send_file(event.chat_id, image_path, caption=caption)
    os.remove(image_path)
    await event.delete()