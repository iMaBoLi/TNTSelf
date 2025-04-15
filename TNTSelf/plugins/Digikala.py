from TNTSelf import client
from telethon.tl.types import InputMediaUploadedPhoto, InputSingleMedia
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
    "wait": "Please wait, searching...",
    "not_found": "No product found for `{}`",
    "product_info": """
**Title:** [{}]({})
**Price:** `{} Toman`
**Rating:** `{}`
**Review Count:** `{}`
    """,
}

@client.Command(command="DigiSearch (.+)")
async def digikala_search(event):
    query = event.pattern_match.group(1).strip()
    await event.reply(STRINGS["wait"])
    search_url = f"https://api.digikala.com/v1/search/?q={query}"

    try:
        response = requests.get(search_url).json()
        products = response.get("data", {}).get("products", [])
    except Exception as e:
        return await event.reply(f"Error contacting Digikala: {e}")

    if not products:
        return await event.reply(STRINGS["not_found"].format(query))

    medias = []

    for product in products[:5]:
        try:
            title = product.get("title_fa", "Unknown")
            price = product.get("price", {}).get("selling_price", "Unknown")
            rating = product.get("rating", {}).get("rate", "Unknown")
            reviews = product.get("review_count", "Unknown")
            product_url = "https://www.digikala.com" + product.get("url", {}).get("uri", "")

            image_url = product.get("images", {}).get("main", {}).get("url", None)
            if not image_url:
                continue

            image_data = requests.get(image_url[0]).content
            image_path = f"tmp_{title[:10]}.jpg"
            with open(image_path, "wb") as f:
                f.write(image_data)

            file = await event.client.upload_file(image_path)
            os.remove(image_path)

            caption = STRINGS["product_info"].format(title, product_url, price, rating, reviews)
            media = InputSingleMedia(
                media=InputMediaUploadedPhoto(file),
                message=caption,
                entities=[]
            )
            medias.append(media)

        except Exception as e:
            await event.reply(str(e))
    for x in medias:
       await event.reply(str(x))
    if medias:
        await event.client.send_file(
            event.chat_id,
            file=medias,
            force_document=False,
            allow_cache=False
        )
    else:
        await event.reply(STRINGS["not_found"].format(query))