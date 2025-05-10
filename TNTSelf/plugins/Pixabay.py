from TNTSelf import client
import requests
import os
import random
import secrets

__INFO__ = {
    "Category": "Tools",
    "Name": "Pixabay",
    "Info": {
        "Help": "To Search And Download Images And Videos From Pixabay!",
        "Commands": {
            "{CMD}SetPixabayKey <Key>": {
                "Help": "To Set Pixabay API Key",
                "Input": {
                    "<Key>": "Pixabay API Key",
                },
            },
            "{CMD}SPix <query>": {
                "Help": "To Search and Download Images From Pixabay",
                "Input": {
                    "<query>": "Query For Search",
                },
            },
            "{CMD}SPixPng <query>": {
                "Help": "To Search and Download Images From Pixabay ( PNG Format )",
                "Input": {
                    "<query>": "Query For Search",
                },
            },
            "{CMD}SVPix <query>": {
                "Help": "To Search and Download Videos From Pixabay",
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
    "error": "**{STR} The Error Occurred During The Pixabay Search!**\n\n**{STR} Error:** ( `{}` )",
    "downloading": "**{STR} Downloading {} For Query** ( `{}` )\n\n`{STR} Please Wait . . .`",
    "uploading": "**{STR} Uploading {} For Query** ( `{}` )\n\n`{STR} Please Wait . . .`",
    "completed": "**{STR} The {} For Query** ( `{}` ) **Downloaded and Sent Successfully!**",
}

def pixabay_photo(event, query, max_images=10):
    api_key = event.client.DB.get_key("PIXABAY_APIKEY")
    if not api_key:
        return False, "Pixabay API Key Not Found!"
    url = "https://pixabay.com/api/"
    params = {
        "key": api_key,
        "q": query,
        "per_page": 100,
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
        imgurl = result.get("largeImageURL")
        if imgurl:
            images.append(imgurl)
        if len(images) >= max_images:
            break
    return True, images

def pixabay_video(event, query, max_videos=5):
    api_key = event.client.DB.get_key("PIXABAY_APIKEY")
    if not api_key:
        return False, "Pixabay API Key Not Found!"
    url = "https://pixabay.com/api/videos"
    params = {
        "key": api_key,
        "q": query,
        "per_page": 100,
    }
    response = requests.get(url, params=params)
    if response.status_code != 200:
        error = response.text
        return False, error
    data = response.json()
    results = data.get("hits", [])
    if not results:
        return False, "No Videos Found!"
    random.shuffle(results)
    quality_order = ["medium", "small", "tiny"]
    videos = []
    for result in results:
        video = result["videos"]
        for quality in quality_order:
            if quality in video:
                vidurl = video[quality]["url"]
                videos.append(vidurl)
                break
        if len(videos) >= max_videos:
            break
    return True, videos

@client.Command(command="SetPixabayKey (.*)")
async def setpixapi(event):
    await event.edit(client.STRINGS["wait"])
    api = event.pattern_match.group(1)
    event.client.DB.set_key("PIXABAY_APIKEY", api)
    await event.edit(client.getstrings(STRINGS)["setapi"].format(api))

@client.Command(command="SPix(Png | )(.*)", limitCmd=60)
async def pixabayphotosearch(event):
    await event.edit(client.STRINGS["wait"])
    sendtype = event.pattern_match.group(1)
    query = event.pattern_match.group(2)[:70].strip()
    if not event.client.DB.get_key("PIXABAY_APIKEY"):
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    downtype = "PNG Images" if "Png" in str(sendtype.title()) else "Images"
    await event.edit(client.getstrings(STRINGS)["downloading"].format(downtype, query))
    status, result = pixabay_photo(event, query)
    if not status:
        return await event.edit(client.getstrings(STRINGS)["error"].format(result))
    photos = []
    token = secrets.token_hex(nbytes=5)
    for i, image_url in enumerate(result):
        imgname = f"Pixabay-{token}{i+1}.png"
        file_path = os.path.join(event.client.PATH, imgname)
        downfile = await client.functions.download_file(image_url, file_path)
        photos.append(downfile)
    await event.edit(client.getstrings(STRINGS)["uploading"].format(downtype, query))
    caption = client.getstrings(STRINGS)["completed"].format(downtype, query)
    if "Png" in str(sendtype.title()):
        await event.client.send_file(event.chat_id, photos, force_document=True)
        await event.edit(caption)
    else:
        await event.client.send_file(event.chat_id, photos, caption=caption, force_document=False)
        await event.delete()
    for file in photos:
        os.remove(file)
        
@client.Command(command="SVPix (.*)", limitCmd=60)
async def pixabayvideosearch(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1)[:70].strip()
    if not event.client.DB.get_key("PIXABAY_APIKEY"):
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    downtype = "Videos"
    await event.edit(client.getstrings(STRINGS)["downloading"].format(downtype, query))
    status, result = pixabay_video(event, query)
    if not status:
        return await event.edit(client.getstrings(STRINGS)["error"].format(result))
    videos = []
    token = secrets.token_hex(nbytes=5)
    for i, video_url in enumerate(result):
        imgname = f"Pixabay-{token}{i+1}.mp4"
        file_path = os.path.join(event.client.PATH, imgname)
        downfile = await client.functions.download_file(video_url, file_path, event=event)
        videos.append(downfile)
    await event.edit(client.getstrings(STRINGS)["uploading"].format(downtype, query))
    caption = client.getstrings(STRINGS)["completed"].format(downtype, query)
    upvideos = []
    for vid in videos:
        callback = event.progress(upload=True, filename=vid)
        upvid = await event.client.upload_file(vid, progress_callback=callback)
        upvideos.append(upvid)
    await event.client.send_file(event.chat_id, upvideos, caption=caption, force_document=False)
    await event.delete()
    for file in videos:
        os.remove(file)