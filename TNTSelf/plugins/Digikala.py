from TNTSelf import client
from telethon.tl.types import InputMediaPhoto, InputPhoto
from telethon.tl.functions.messages import UploadMediaRequest
from telethon.tl.types import InputSingleMedia
import requests
import os

__INFO__ = {
    "Category": "Usage",
    "Name": "Digikala",
    "Info": {
        "Help": "To Search Within Digikala Website",
        "Commands": {
            "{CMD}DigiSearch <query>": {
                "Help": "Search On Digikala",
                "Input": {
                    "<query>": "Search Query",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "not": "**{STR} The Digikala Product For** ( `{}` ) **Is Not Found!**",
    "caption": "**{STR} Product:** ( [{}]({}) )\n\n**{STR} Price:** ( `{}` )\n**{STR} Rating:** ( `{}` )\n**{STR} Reviews:** ( `{}` )",
}

@client.Command(command="DigiSearch (.*)")
async def digikalasearch(event):
    await event.edit(client.STRINGS["wait"])
    query = str(event.pattern_match.group(1))[:70]
    search_url = f"https://api.digikala.com/v1/search/?q={query}"
    results = requests.get(search_url).json()
    items = results["data"]["products"]
    if not items:
        return await event.edit(client.getstrings(STRINGS)["not"].format(query))
    medias = []
    photos = []
    for item in items[:5]:
        title = item.get("title_fa", "Not-TiTle")
        price = item.get("price", {}).get("selling_price", "Not-Price")
        rating = item.get("rating", {}).get("rate", "Not-Rating")
        review_count = item.get("review_count", "Not-Reviews")
        product_url = item.get("url", {}).get("uri", "")
        product_url = "https://www.digikala.com" + product_url
        caption = client.getstrings(STRINGS)["caption"].format(title, product_url, price, rating, review_count)
        photourl = item.get("images", {}).get("main", {}).get("url")
        if not photourl:
            continue
        phfile = event.client.PATH + title[:10] + ".jpg"
        photo = await client.functions.download_file(photourl[0], phfile)
        photos.append(photo)
        file = await event.client.upload_file(photo)
        if not file or not hasattr(file, 'id'):
            continue
        medias.append(InputSingleMedia(media=file.id, message=caption))
    if medias:
        await event.client.send_file(event.chat_id, file=[m for m in medias if m])
        await event.delete()
    else:
        await event.edit(client.getstrings(STRINGS)["not"].format(query))
    for photo in photos:
        os.remove(photo)