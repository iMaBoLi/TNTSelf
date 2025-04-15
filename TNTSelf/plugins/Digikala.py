from TNTSelf import client
from telethon import functions, types
import requests
import os
import re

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
    medias = []
    for product in products[:2]:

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

        caption = client.getstrings(STRINGS)["product_info"].format(title, product_url, price, rating, reviews).strip()

        image_path = f"DIGI_{str(pid)}.jpg"
        await client.functions.download_file(image_url[0], image_path)
        
        simage = await event.client.send_file("me", image_path)

        file = await event.client.upload_file(image_path)
        
        upphoto = types.InputMediaUploadedPhoto(
            file=file,
            spoiler=True,
            stickers=[types.InputDocument(
                id=simage.photo.id,
                access_hash=simage.photo.access_hash,
                file_reference=simage.photo.file_reference,
            )],
            ttl_seconds=42,
        )
        
        media = types.InputSingleMedia(
            media=upphoto,
            message=caption,
        )
        
        medias.append(media)
        #os.remove(image_path)

    if medias:
        await event.client(functions.messages.SendMultiMediaRequest(
            peer=event.chat_id,
            multi_media=medias,
             noforwards=True,
            update_stickersets_order=True,
            invert_media=True,
            allow_paid_floodskip=True,
            effect=-12398745604826,
        ))
    else:
        await event.reply(STRINGS["not_media"].format(query))