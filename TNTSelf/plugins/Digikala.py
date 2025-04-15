from TNTSelf import client
from telethon.tl.types import InputMediaPhoto, InputSingleMedia
import requests
import os
import re

__INFO__ = {
    "Category": "Usage",
    "Name": "Digikala",
    "Info": {
        "Help": "Search products on Digikala website",
        "Commands": {
            "{CMD}DigiSearch <query>": {
                "Help": "Search Digikala for a product",
                "Input": {
                    "<query>": "Search term",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "wait": "Please wait, searching...",
    "not_found": "No products found for `{}`.",
    "not_media": "No media found for `{}`.",
    "product_info": """
**Title:** [{}]({})
**Price:** `{} Toman`
**Rating:** `{}`
**Reviews:** `{}`
    """,
}

@client.Command(command="DigiSearch (.+)")
async def digikala_search(event):
    query = event.pattern_match.group(1).strip()
    if not query:
        return await event.reply("Please provide a search term.")
    
    await event.reply(STRINGS["wait"])
    search_url = f"https://api.digikala.com/v1/search/?q={query}"

    try:
        response = requests.get(search_url).json()
        products = response.get("data", {}).get("products", [])
    except Exception as e:
        return await event.reply(f"Error connecting to Digikala: {e}")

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

            image_url = product.get("images", {}).get("main", {}).get("url")
            if not image_url:
                continue

            image_data = requests.get(image_url).content
            safe_title = re.sub(r"[\\/*?\"<>|]", "", title)[:10]
            image_path = f"{safe_title}.jpg"
            with open(image_path, "wb") as f:
                f.write(image_data)

            file = await event.client.upload_file(image_path)
            caption = STRINGS["product_info"].format(title, product_url, price, rating, reviews).strip()
            medias.append(InputSingleMedia(media=file, message=caption))
            os.remove(image_path)
        except:
            continue

    if medias:
        await event.client.send_file(event.chat_id, medias, caption=None)
    else:
        await event.reply(STRINGS["not_media"].format(query))