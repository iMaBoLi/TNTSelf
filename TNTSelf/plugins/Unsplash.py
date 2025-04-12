from TNTSelf import client
import requests
import os
import random

__INFO__ = {
    "Category": "Tools",
    "Name": "Unsplash",
    "Info": {
        "Help": "Search and download images from Unsplash!",
        "Commands": {
            "{CMD}SetUnsplashKey <Key>": {
                "Help": "To Set Unsplash API Key",
                "Input": {
                    "<Key>": "Unsplash API Key",
                },
            },
            "{CMD}UnsplashSearch <query>": {
                "Help": "To Search and Download Images from Unsplash",
                "Input": {
                    "<query>": "Search Keywords",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "setapi": "**{STR} The Unsplash API Key** ( `{}` ) **Has Been Saved!**",
    "notsave": "**{STR} The Unsplash API Key Is Not Saved!**",
    "notfound": "**{STR} No Images Found for Your Query!**",
    "error": "**{STR} An Error Occurred During the Search!**\n\n**{STR} Error:** ( `{}` )",
    "downloading": "**{STR} Downloading Images For Query** ( `{}` )\n\n`{STR} Please Wait . . .`",
    "completed": "**{STR} Images For Query** ( `{}` ) **Downloaded and Sent Successfully!**",
}

def unsplash_search(event, query):
    api_key = event.client.DB.get_key("UNSPLASH_APIKEY")
    if not api_key:
        return False, "Unsplash API Key Not Found"
    url = "https://api.unsplash.com/search/photos"
    params = {
        "query": query,
        "page": random.randint(1, 3),
        "per_page": 50,
        "client_id": api_key,
        "order_by": "relevant",
        "content_filter": "high",
    }
    response = requests.get(url, params=params)
    data = response.json()
    if response.status_code != 200:
        errors = data.get("errors", [])
        if errors:
            return False, errors[0]
        return False, f"HTTP Error {response.status_code}"
    results = data.get("results", [])
    if not results:
        return False, "No Images Found"
    results = client.functions.shuffle(results, 3)
    images = [result["urls"]["raw"] for result in results[:10]]
    return True, images

@client.Command(command="SetUnsplashKey (.*)")
async def save_unsplash_api(event):
    await event.edit(client.STRINGS["wait"])
    api = event.pattern_match.group(1)
    event.client.DB.set_key("UNSPLASH_APIKEY", api)
    await event.edit(client.getstrings(STRINGS)["setapi"].format(api))

@client.Command(command="SUnsplash(Png | )(.*)", limitCmd=60)
async def unsplash_search_cmd(event):
    await event.edit(client.STRINGS["wait"])
    event.client.loop.create_task(handle_unsplash_search(event))

async def handle_unsplash_search(event):
    sendtype = event.pattern_match.group(1)
    query = event.pattern_match.group(2)[:70].strip()
    if not event.client.DB.get_key("UNSPLASH_APIKEY"):
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    await event.edit(client.getstrings(STRINGS)["downloading"].format(query))
    status, result = unsplash_search(event, query)
    if not status:
        return await event.edit(client.getstrings(STRINGS)["error"].format(result))
    downloaded_files = []
    try:
        for i, image_url in enumerate(result):
            imgname = f"UnsImage_{query[:8]}_{i+1}.png"
            file_path = os.path.join(event.client.PATH, imgname)
            downfile = await client.functions.download_file(image_url, file_path)
            downloaded_files.append(downfile)
        if downloaded_files:
            caption = client.getstrings(STRINGS)["completed"].format(query)
            if "Png" in str(sendtype.title()):
                await event.client.send_file(event.chat_id, downloaded_files, force_document=True)
                await event.edit(caption)
            else:
                await event.client.send_file(event.chat_id, downloaded_files, caption=caption, force_document=False)
                await event.delete()
        else:
            await event.edit(client.getstrings(STRINGS)["notfound"])
    except Exception as error:
        return await event.edit(client.getstrings(STRINGS)["error"].format(error))
    finally:
        for file in downloaded_files:
            if os.path.exists(file):
                os.remove(file)