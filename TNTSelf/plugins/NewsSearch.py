from TNTSelf import client
import requests

__INFO__ = {
    "Category": "Usage",
    "Name": "News",
    "Info": {
        "Help": "To Get Last News From Sites!",
        "Commands": {
            "{CMD}SNews <Site>": {
                "Help": "Get News",
                "Input": {
                    "<Site>": "Text For Search",
                },
                "Vars": ["IRINN", "Rasnim", "Varzesh3", "Mehr", "Irna", "Mizan"]
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "news": "**{STR} {} News:**\n**{STR} Title:** ( `{}` )\n\n",
}

TOKEN = "595772:678419731ec23"

@client.Command(command="SNews (IRINN|Rasnim|Varzesh3|Mehr|Irna|Mizan)")
async def getnews(event):
    await event.edit(client.STRINGS["wait"])
    site = event.pattern_match.group(1).lower()
    newslink = f"https://one-api.ir/rss/?token={TOKEN}&action={site}"
    news = requests.get(newslink).json()["result"]
    text = client.getstrings(STRINGS)["news"].format(site.title(), news["title"])
    row = 1
    for result in news["item"]:
        title = f'[{result["title"]}]({result["link"]})'
        description = result["description"] if len(result["description"]) <= 200 else result["description"][:200] + " ..."
        text += f"**{row} -** {title}\n( `{description}` )\n\n"
        if row >= 5: break
        row += 1
    await event.edit(text)