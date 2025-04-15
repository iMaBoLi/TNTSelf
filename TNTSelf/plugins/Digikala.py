from TNTSelf import client
from telethon.tl.types import InputMediaPhoto
import requests
import os

__INFO__ = {
    "Category": "Usage",
    "Name": "Digikala",
    "Info": {
        "Help": "Search products on Digikala",
        "Commands": {
            "{CMD}DigiSearch <query>": {
                "Help": "Search for products",
                "Input": {
                    "<query>": "Product name",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "not_found": "**{STR} The Products For** ( `{}` ) **Is Not Not Founded!**",
    "product_info": """
**{STR} Title:** ( [{}]({}) )\n
**{STR} Price:** ( `{:,} ﷼` )
**{STR} Rating:** ( `{}` )
**{STR} Review Count:** ( `{}` )
    """,
}

@client.Command(command="DigiSearch (.+)")
async def digikalasearch(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1).strip()
    search_url = f"https://api.digikala.com/v1/search/?q={query}"
    response = requests.get(search_url).json()
    products = response.get("data", {}).get("products", [])
    if not products:
        return await event.reply(client.getstrings(STRINGS)["not_found"].format(query))
    for product in products[:3]:
        title = product.get("title_fa", "Unknown") + " - " + product.get("title_en", "Unknown")
        price = product.get("default_variant", {}).get("price", {}).get("selling_price", 0)
        rating = round(product.get("rating", {}).get("rate", 0))
        rating = str(rating) + " %"
        reviews = product.get("rating", {}).get("count", 0)
        product_url = "https://www.digikala.com" + product.get("url", {}).get("uri", "")
        image_url = product.get("images", {}).get("main", {}).get("url", None)
        imagepath = event.client.PATH + f"DIGI_{title[:10]}.jpg"
        image = None
        try:
            image = await client.functions.download_file(image_url[0], imagepath)
        except:
            pass
        caption = client.getstrings(STRINGS)["product_info"].format(title, product_url, price, rating, reviews)
        await event.respond(caption, file=imagepath)
        await event.delete()
        os.remove(imagepath)