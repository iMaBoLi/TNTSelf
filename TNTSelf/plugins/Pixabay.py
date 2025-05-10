from TNTSelf import client
import requests
import os
import random

__INFO__ = {
    "Category": "Tools",
    "Name": "Pixabay",
    "Info": {
        "Help": "To Search And Download Images From Pixabay!",
        "Commands": {
            "{CMD}SetPixabayKey <Key>": {
                "Help": "To Set Pixabay API Key",
                "Input": {
                    "<Key>": "Pixabay API Key",
                },
            },
            "{CMD}SPixabay <query>": {
                "Help": "To Search and Download Images From Pixabay",
                "Input": {
                    "<query>": "Query For Search",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "setapi": "**{STR} The Pixabay API Key** ( `{}` ) **Has Been Saved!**",
    "notsave": "**{STR} The Pixabay API Key Is Not Saved!**",
    "notfound": "**{STR} No Images Found for Your Query!**",
    "error": "**{STR} An Error Occurred During the Search!**\n\n**{STR} Error:** ( `{}` )",
    "downloading": "**{STR} Downloading Images For Query** ( `{}` )\n\n`{STR} Please Wait . . .`",
    "completed": "**{STR} Images For Query** ( `{}` ) **Downloaded and Sent Successfully!**",
}

def pixabay_search(event, query, max_images=10):
    api_key = event.client.DB.get_key("PIXABAY_APIKEY")
    if not api_key:
        return False, "Pixabay API Key Not Found"
    url = "https://pixabay.com/api/"
    params = {
        "q": query,
        "per_page": 50,
        "key": api_key,
        "order": "popular",
        "image_type": "photo",
    }
    response = requests.get(url, params=params)
    if response.status_code != 200:
        error = response.text
        return False, error
    data = response.json()
    results = data.get("hits", [])
    if not results:
        return False, "No Images Found!"
    random.shuffle(results)
    images = []
    for result in results:
        imgurl = result.get("largeImageURL", None) or result.get("webformatURL", None)
        if imgurl:
            images.append(imgurl)
        if len(images) >= max_images:
            break
    return True, images

@client.Command(command="SetPixabayKey (.*)")
async def save_pixabay_api(event):
    await event.edit(client.STRINGS["wait"])
    api = event.pattern_match.group(1)
    event.client.DB.set_key("PIXABAY_APIKEY", api)
    await event.edit(client.getstrings(STRINGS)["setapi"].format(api))

@client.Command(command="SPixabay(Png | )(.*)", limitCmd=60)
async def pixabay_search_cmd(event):
    await event.edit(client.STRINGS["wait"])
    sendtype = event.pattern_match.group(1)
    query = event.pattern_match.group(2)[:70].strip()
    if not event.client.DB.get_key("PIXABAY_APIKEY"):
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    await event.edit(client.getstrings(STRINGS)["downloading"].format(query))
    status, result = pixabay_search(event, query)
    if not status:
        return await event.edit(client.getstrings(STRINGS)["error"].format(result))
    photos = []
    try:
        for i, image_url in enumerate(result):
            imgname = f"PixImage_{query[:8]}_{i+1}.png"
            file_path = os.path.join(event.client.PATH, imgname)
            downfile = await client.functions.download_file(image_url, file_path)
            photos.append(downfile)
        if photos:
            caption = client.getstrings(STRINGS)["completed"].format(query)
            if "Png" in str(sendtype.title()):
                await event.client.send_file(event.chat_id, photos, force_document=True)
                await event.edit(caption)
            else:
                await event.client.send_file(event.chat_id, photos, caption=caption, force_document=False)
                await event.delete()
        else:
            await event.edit(client.getstrings(STRINGS)["notfound"])
    except Exception as error:
        return await event.edit(client.getstrings(STRINGS)["error"].format(error))
    finally:
        for file in photos:
            if os.path.exists(file):
                os.remove(file)