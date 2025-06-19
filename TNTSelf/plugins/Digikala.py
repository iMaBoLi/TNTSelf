from TNTSelf import client
from telethon import functions, types
import requests
import os
import re

__NAME__ = "Digikala"
__INFO__ = {
    "Help": "To Search And Getting Products On Digikala!",
    "Commands": {
        "{CMD}SDigi <query>": {
            "Help": "To Search For Products",
            "Input": {
                "<query>": "Product Name"
            }
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notdigi": "**{STR} The Digikala Products For** ( `{}` ) **Is Not Not Founded!**",
    "notresult": "**{STR} The Digikala Products Is Not Not Founded!**",
    "digininfo": """
**{STR} Title:** ( [{}]({}) )\n
**{STR} Price:** ( `{:,} ﷼` )
**{STR} Rating:** ( `{}` )
**{STR} Review Count:** ( `{}` )
    """,
    "products": "**__{STR} The Digikala Products For**__ ( `{}` ) **__Is Sended!**__",
}

@client.Command(command="SDigi (.+)")
async def digikalasearch(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1).strip()
    search_url = f"https://api.digikala.com/v1/search/?q={query}"
    response = requests.get(search_url)
    if response.status_code != 200:
        return await event.reply(client.getstrings(STRINGS)["notresult"])
    response = response.json()
    products = response.get("data", {}).get("products", [])
    if not products:
        return await event.reply(client.getstrings(STRINGS)["notdigi"].format(query))
    medias = []
    for product in products[:9]:
        image_url = product.get("images", {}).get("main", {}).get("url", None)
        if not image_url:
            continue
        pid = product.get("id", 0000000)
        title = product.get("title_fa", "Unknown") + " - " + product.get("title_en", "Unknown")
        price = product.get("default_variant", {}).get("price", {}).get("selling_price", 0)
        rating = round(product.get("rating", {}).get("rate", 0))
        rating = str(rating) + " %"
        reviews = product.get("rating", {}).get("count", 0)
        product_url = "https://www.digikala.com" + product.get("url", {}).get("uri", "")
        caption = client.getstrings(STRINGS)["digininfo"].format(title, product_url, price, rating, reviews).strip()
        image_path = f"DIGI_{str(pid)}.jpg"
        await client.functions.download_file(image_url[0], image_path)
        medias.append({"image":image_path, "caption": caption})
    if medias:
        photos = [img["image"] for img in medias]
        messages = await event.client.send_file(event.chat_id, photos)
        for i, msg in enumerate(messages):
            caption = medias[i]["caption"]
            await msg.edit(caption)
            os.remove(medias[i]["image"])
        await messages[0].reply(client.getstrings(STRINGS)["products"].format(query))
        await event.delete()
    else:
        await event.edit(STRINGS["notdigi"].format(query))