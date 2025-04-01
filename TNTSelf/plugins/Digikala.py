from TNTSelf import client
from telethon.tl.types import InputMediaPhoto, InputPhoto
from telethon.tl.functions.messages import UploadMediaRequest
import requests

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
    "search": "**{STR} Searching In Digikala For Query:** ( `{}` )",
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
    message = client.getstrings(STRINGS)["search"].format(query)
    medias = []
    for item in items[:5]:
        title = item.get("title_fa", "Not-TiTle")
        price = item.get("price", {}).get("selling_price", "Not-Price")
        rating = item.get("rating", {}).get("rate", "Not-Rating")
        review_count = item.get("review_count", "Not-Reviews")
        product_url = item.get("url", {}).get("uri", "")
        product_url = "https://www.digikala.com" + product_url
        caption = client.getstrings(STRINGS)["caption"].format(title, product_url, price, rating, review_count)
        photourl = item.get("images", {}).get("main", {}).get("url", ["https://www.digikala.com/mag/wp-content/uploads/2020/09/logo.jpg"])
        phfile = event.client.PATH + title + ".jpg"
        photo = await client.functions.download_file(photourl[0], phfile)
        file = await event.client.upload_file(photo)
        input_photo = await event.client(UploadMediaRequest(event.chat_id, InputMediaPhoto(file)))
        medias.append(InputPhoto(id=input_photo.id, access_hash=input_photo.access_hash, file_reference=input_photo.file_reference, caption=caption))
    await event.client.send_file(event.chat_id, file=medias)
    await event.delete()