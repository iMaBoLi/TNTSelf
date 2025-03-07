from TNTSelf import client
import requests

__INFO__ = {
    "Category": "Tools",
    "Name": "Arz",
    "Info": {
        "Help": "To Get Arz Prices!",
        "Commands": {
            "{CMD}SArz": {
                "Help": "To Get Prices",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "arz": """
**{STR} Arz Prices:**
**  • Dollar-$:** ( `{}` ﷼ )
**  • Euro-€:** ( `{}` ﷼ )\n
**{STR} Gold Prices:**
**  • Geram-24:** ( `{}` ﷼ )
**  • Geram-18:** ( `{}` ﷼ )
**  • Ab Shode:** ( `{}` ﷼ )
**  • Mesghal:** ( `{}` ﷼ )\n
**{STR} Coin Prices:**
**  • Tamam Seke:** ( `{}` ﷼ )
**  • Nim Seke:** ( `{}` ﷼ )
**  • Rob Seke:** ( `{}` ﷼ )
""",
}

TOKEN = "595772:678419731ec23"

@client.Command(command="SArz")
async def getarz(event):
    await event.edit(client.STRINGS["wait"])
    prlink = f"https://one-api.ir/price/?token={TOKEN}&action=tgju"
    prices = requests.get(prlink).json()["result"]
    text = client.getstrings(STRINGS)["arz"].format(
        prices["currencies"]["dollar"]["p"],
        prices["currencies"]["eur"]["p"],
        prices["gold"]["geram24"]["p"],
        prices["gold"]["geram18"]["p"],
        prices["gold"]["ab_shode"]["p"],
        prices["gold"]["mesghal"]["p"],
        prices["coin"]["sekeb"]["p"],
        prices["coin"]["nim"]["p"],
        prices["coin"]["rob"]["p"],
    )
    await event.edit(text=text)