from TNTSelf import client
from telethon import types
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
from datetime import datetime
import requests
import os
import json

__INFO__ = {
    "Category": "Usage",
    "Name": "Spotify",
    "Info": {
        "Help": "To Manage And Download Spotify Medias!",
        "Commands": {
            "{CMD}SetSpotifyKey <ClientID>|<ClientSecret>|<RedirectURI>": {
                "Help": "To Set Spotify Credentials",
                "Input": {
                    "<ClientID>|<ClientSecret>|<RedirectURI>": "Credentials For Spotify Access",
                },
            },
            "{CMD}SpotifySearch <query>": {
                "Help": "To Search Tracks",
                "Input": {
                    "<query>": "Query For Search",
                },
            },
            "{CMD}SpotifyTrack <trackid>": {
                "Help": "To Get Track Info",
                "Input": {
                    "<trackid>": "ID For Track",
                },
            },
            "{CMD}SpotifyUser <username>": {
                "Help": "To Get User Info",
                "Input": {
                    "<username>": "Username Of Spotify User",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "invkey": "**{STR} The Spotify Credentials Is Invalid!**\n\n**{STR} Client ID:** ( `{}` )\n**{STR} Client Secret:** ( `{}` )",
    "setkey": "**{STR} The Spotify Credentials Has Been Saved!**\n\n**{STR} Client ID:** ( `{}` )\n**{STR} Client Secret:** ( `{}` )",
    "nokey": "**{STR} The Spotify Credentials Is Not Saved!**",
    "notsearch": "**{STR} The Spotify Search For Query** ( `{}` ) **Is Not Founded!**",
    "searchinfo": "**{STR} Title:** ( `{}` )\n\n**{STR} Track ID:** ( `{}` )\n**{STR} Genre:** ( `{}` )\n**{STR} Label:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n**{STR} Uploader:** ( `{}` - `{}` )\n\n**[{STR} Get Track Info]({})**\n**[{STR} Get User Info]({})**",
    "searchresults": "**{STR} The Spotify Tracks For Query** ( `{}` ) **Is Sended!**",
    "nottrack": "**{STR} The Spotify Track ID** ( `{}` ) **Is Not Founded!**",
    "trackinfo": "**{STR} Title:** ( `{}` )\n\n**{STR} Track ID:** ( `{}` )\n**{STR} Genre:** ( `{}` )\n**{STR} Label:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n**{STR} Uploader:** ( `{}` - `{}` )\n**{STR} Link:** ( {} )\n\n**{STR} Description:** ( `{}` )",
    "notuser": "**{STR} The Spotify User** ( `{}` ) **Is Not Founded!**",
    "userinfo": "**{STR} Full Name:** ( `{}` )\n\n**{STR} User ID:** ( `{}` )\n**{STR} Tracks:** ( `{}` )\n**{STR} PlayLists:** ( `{}` )\n**{STR} Followers:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Link:** ( {} )\n\n**{STR} Description:** ( `{}` )",
}

def get_spotify_client(event):
    creds = event.client.DB.get_key("SPOTIFY_KEY") or {}
    if not creds:
        return None
    try:
        cid = creds["id"]
        secret = creds["secret"]
        sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(client_id=cid,client_secret=secret))
        return sp
    except:
        return None

@client.Command(command="SetSpotifyKey (.*)\|(.*)")
async def setspotifykey(event):
    await event.edit(client.STRINGS["wait"])
    cid = event.pattern_match.group(1)
    secret = event.pattern_match.group(2)
    try:
        spotipy.Spotify(auth_manager=SpotifyClientCredentials(client_id=cid, client_secret=secret))
    except:
        return await event.edit(client.getstrings(STRINGS)["invkey"].format(cid, secret))
    event.client.DB.set_key("SPOTIFY_KEY", {"id": cid, "secret": secret})
    await event.edit(client.getstrings(STRINGS)["setkey"].format(cid, secret))

@client.Command(command="SpotifySearch (.*)")
async def spotifysearch(event):
    await event.edit(client.STRINGS["wait"])
    query = str(event.pattern_match.group(1))
    spkeys = event.client.DB.get_key("SPOTIFY_KEY") or {}
    if not spkeys:
        return await event.edit(client.getstrings(STRINGS)["nokey"])
    cid = spkeys["id"]
    secret = spkeys["secret"]
    try:
        spotify = spotipy.Spotify(auth_manager=SpotifyClientCredentials(client_id=cid, client_secret=secret))
    except:
        return await event.edit(client.getstrings(STRINGS)["invkey"].format(cid, secret))
    results = spotify.search(q=query, type="track", limit=9)["tracks"]["items"]
    if not results:
        return await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))
    medias = []
    for result in results:
        trackid = result["id"]
        user = result["artists"][0]
        sharetrack = f"http://t.me/share/text?text={client.CMD}SpotifyTrack+{trackid}"
        shareuser = f"http://t.me/share/text?text={client.CMD}SpotifyUser+{user['id']}"
        caption = client.getstrings(STRINGS)["searchinfo"].format(result["name"], trackid, "-", "-", 0, client.functions.convert_time(result["duration_ms"]), user["name"], user["id"], sharetrack, shareuser)
        image_url = result["album"]["images"][0]["url"] if result["album"]["images"] else None
        if not image_url: continue
        image_path = event.client.PATH + f"SPOTIFY_{trackid}.jpg"
        await client.functions.download_file(image_url, image_path)
        medias.append({"image": image_path, "caption": caption})
    if medias:
        photos = [img["image"] for img in medias]
        messages = await event.client.send_file(event.chat_id, photos)
        for i, msg in enumerate(messages):
            await msg.edit(medias[i]["caption"])
            os.remove(medias[i]["image"])
        await messages[0].reply(client.getstrings(STRINGS)["searchresults"].format(query))
        await event.delete()
    else:
        return await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))

@client.Command(command="SpotifyTrack (.*)")
async def spotifytrack(event):
    await event.edit(client.STRINGS["wait"])
    trackid = event.pattern_match.group(1)
    spkeys = event.client.DB.get_key("SPOTIFY_KEY") or {}
    if not spkeys:
        return await event.edit(client.getstrings(STRINGS)["nokey"])
    cid = spkeys["id"]
    secret = spkeys["secret"]
    try:
        spotify = spotipy.Spotify(auth_manager=SpotifyClientCredentials(client_id=cid, client_secret=secret))
    except:
        return await event.edit(client.getstrings(STRINGS)["invkey"].format(cid, secret))
    try:
        track = spotify.track(trackid)
    except:
        return await event.edit(client.getstrings(STRINGS)["nottrack"].format(trackid))
    file = "m.txt"
    res = str(json.dumps(track, indent=4))
    open(file, "w").write(res)
    user = track["artists"][0]
    caption = client.getstrings(STRINGS)["trackinfo"].format(track["name"], trackid, "-", "-", 0, client.functions.convert_time(track["duration_ms"]), user["name"], user["id"], track["external_urls"]["spotify"], "-")
    image_url = track["album"]["images"][0]["url"] if track["album"]["images"] else None
    image_path = event.client.PATH + f"SPOTIFY_{trackid}.jpg"
    await client.functions.download_file(image_url, image_path)
    await event.client.send_file(event.chat_id, image_path, caption=caption)
    os.remove(image_path)
    await event.delete()

@client.Command(command="SpotifyUser (.*)")
async def spotifyuser(event):
    await event.edit(client.STRINGS["wait"])
    userid = event.pattern_match.group(1)
    spkeys = event.client.DB.get_key("SPOTIFY_KEY") or {}
    if not spkeys:
        return await event.edit(client.getstrings(STRINGS)["nokey"])
    cid = spkeys["id"]
    secret = spkeys["secret"]
    try:
        spotify = spotipy.Spotify(auth_manager=SpotifyClientCredentials(client_id=cid, client_secret=secret))
    except:
        return await event.edit(client.getstrings(STRINGS)["invkey"].format(cid, secret))
    try:
        userinfo = spotify.user(userid)
    except:
        return await event.edit(client.getstrings(STRINGS)["notuser"].format(userid))
    caption = client.getstrings(STRINGS)["userinfo"].format(userinfo["display_name"], userinfo["id"], "-", "-", userinfo["followers"]["total"], "-", userinfo["external_urls"]["spotify"], "-")
    image_url = userinfo["images"][0]["url"] if userinfo["images"] else None
    image_path = event.client.PATH + f"SPOTIFYUSER_{userid}.jpg"
    await client.functions.download_file(image_url, image_path)
    await event.client.send_file(event.chat_id, image_path, caption=caption)
    os.remove(image_path)
    await event.delete()