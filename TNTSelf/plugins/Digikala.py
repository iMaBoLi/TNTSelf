from TNTSelf import client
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
    "search": "**{STR} Query:** ( `{}` )\n\n**{STR} Title:** ( `{}` )\n\n`{}`"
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
    for item in items[:5]:
        title = item.get("title_fa", "Not-TiTle")
        price = item.get("price", {}).get("selling_price", "Not-Price")
        rating = item.get("rating", {}).get("rate", "No rating")
        review_count = item.get("review_count", "No reviews")
        product_url = item.get("url", {}).get("uri", "https://www.digikala.com")
        message += client.getstrings(STRINGS)["product"].format(title, product_url, price, rating, review_count)
    await event.edit(message)