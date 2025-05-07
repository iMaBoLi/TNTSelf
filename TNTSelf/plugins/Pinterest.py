from TNTSelf import client
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote
import json
import os
import secrets
import random

__INFO__ = {
    "Category": "Tools",
    "Name": "Pinterest",
    "Info": {
        "Help": "To Search And Download Images From Pinterest!",
        "Commands": {
            "{CMD}SPin <query>": {
                "Help": "To Search Images",
                "Input": {
                    "<query>": "Query For Search",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "notsearch": "**{STR} The Pinterest Images For Query** ( `{}` ) **Is Not Founded!**",
    "downloading": "**{STR} Downloading Pinterest Images For Query** ( `{}` )\n\n`{STR} Please Wait . . .`",
    "caption": "**{STR} The Pinterest Images For Query** ( `{}` ) **Downloaded and Sent Successfully!**",
}

def search_pinterest(query):
    fquery = quote(query, safe="")
    url = f"https://www.pinterest.com/search/pins/?rs=typed&q={fquery}"
    headers = {
        "User-Agent": "Mozilla/5.0 (iPad; CPU OS 8_1_1 like Mac OS X) AppleWebKit/600.1.4 (KHTML, like Gecko) Version/8.0 Mobile/12B435 Safari/600.1.4"
    }
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, "html.parser")
    script_tag = soup.find("script", id="__PWS_INITIAL_PROPS__")
    if script_tag:
        result = json.loads(script_tag.string)
        dpins = result.get("initialReduxState", {}).get("pins", {})
        items = list(dpins.items())
        random.shuffle(items)
        pins = dict(items)
        return pins
    else:
        return {}

@client.Command(command=r"SPin(Png | )(.*)", limitCmd=60)
async def pinterestsearch(event):
    await event.edit(client.STRINGS["wait"])
    sendtype = event.pattern_match.group(1)
    query = event.pattern_match.group(2)[:70].strip()
    results = search_pinterest(query)
    if not results:
        return await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))
    await event.edit(client.getstrings(STRINGS)["downloading"].format(query))
    photos = []
    for result in results:
        pininfo = results[result]
        token = secrets.token_hex(nbytes=5)
        imagepath = event.client.PATH + f'PINTEREST-{token}-{result}.png'
        imgurls = pininfo["images"]
        bimage = max(imgurls.values(), key=lambda x: x["width"] + x["height"])
        imageurl = bimage["url"]
        await client.functions.download_file(imageurl, imagepath)
        photos.append(imagepath)
        if len(photos) >= 10:
            break
    if photos:
        caption = client.getstrings(STRINGS)["caption"].format(query)
        if "Png" in str(sendtype.title()):
            await event.client.send_file(event.chat_id, photos, force_document=True)
            await event.edit(caption)
        else:
            await event.client.send_file(event.chat_id, photos, caption=caption, force_document=False)
            await event.delete()
    else:
        text = client.getstrings(STRINGS)["notsearch"].format(query)
        await event.edit(text)