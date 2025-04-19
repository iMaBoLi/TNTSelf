from TNTSelf import client
import requests
import json

__INFO__ = {
    "Category": "Tools",
    "Name": "Crypto Price",
    "Info": {
        "Help": "To Get Digital Crypto Prices!",
        "Commands": {
            "{CMD}SCrypto": {
                "Help": "To Get Best Crypto Prices",
            },
            "{CMD}Scrypto <Crypto>": {
                "Help": "To Get Crypto Price",
                "Input": {
                    "<Crypto>": "Crypto Name",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "notcrypto": "**{STR} The Digital Crypto** ( `{}` ) **Is Not Found!**",
    "notres": "**{STR} Error Get Digital Crypto Price!**\n**{STR} Error:** ( `{}` )",
    "cryptoprice": "**{STR} Digital Crypto:** ( `{}` )\n\n**• Price:** ( `{:,}` ﷼ )\n**• USDT Price:** ( `{:,}$` )\n**• High Price:** (  `{:,}` ﷼ )\n**• Low Price:** ( `{:,}` ﷼ )\n\n**• Change:** ( `{}%` `{}` )",
    "bestprice": "**{STR} Best Crypto Prices:**\n\n",
    "bestcrypto": "  **• Name:** ( `{}` )\n**     - Price:** ( `{:,}` ﷼ )\n**     - USDT Price:** ( `{:,}$` )\n**     - High Price:** (  `{:,}` ﷼ )\n**     - Low Price:** ( `{:,}` ﷼ )\n**     - Change:** ( `{}%` `{}` )\n\n",
}

headers = requests.utils.default_headers()
headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/56.0.2924.87 Safari/537.36"

@client.Command(command="SCrypto ?(.*)?")
async def cryptoprice(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1)
    if query:
        srccrypto = query.lower().replace(" ", "%20")
        link = f"https://api.nobitex.ir/market/stats?srcCrypto={srccrypto}&dstCrypto=rls"
        result = await client.functions.request(link, headers=headers)
        result = json.loads(result)
        if result["status"] == "ok":
            if not result["stats"].get(f"{srccrypto}-rls", None):
                return await event.edit(client.getstrings(STRINGS)["notcrypto"].format(query))
            cryptoinfo = result["stats"][f"{srccrypto}-rls"]
            changepos = str(cryptoinfo["dayChange"])
            changepos = "🔴" if changepos.startswith("-") else ("🟢" if changepos != "0" else "⚪️")
            text = client.getstrings(STRINGS)["cryptoprice"].format(query, int(float(cryptoinfo["latest"])), int(float(result["global"]["binance"][srccrypto])), int(float(cryptoinfo["dayHigh"])), int(float(cryptoinfo["dayLow"])), cryptoinfo["dayChange"], changepos)
            await event.edit(text)
        elif result["status"] == "failed":
            if result["code"] == "InvalidCrypto":
                return await event.edit(client.getstrings(STRINGS)["notcrypto"].format(query))
            else:
                error = result["message"].title()
                return await event.edit(client.getstrings(STRINGS)["notres"].format(error))
    else:
        BESTCRYPTOS = "btc,eth,ton,trx,bnb,doge,not,doge,shib"
        link = "https://api.nobitex.ir/market/stats?dstCrypto=rls"
        result = await client.functions.request(link, headers=headers)
        result = json.loads(result)
        text = client.getstrings(STRINGS)["bestprice"]
        for crypto in BESTCRYPTOS.split(","):
            cryptoname = crypto.upper()
            cryptoinfo = result["stats"][crypto + "-rls"]
            changepos = str(cryptoinfo["dayChange"])
            changepos = "🔴" if changepos.startswith("-") else ("🟢" if changepos != "0" else "⚪️")
            single = client.getstrings(STRINGS)["bestcrypto"]
            text += single.format(cryptoname, int(float(cryptoinfo["latest"])), int(float(result["global"]["binance"][cryptoname.lower()])), int(float(cryptoinfo["dayHigh"])), int(float(cryptoinfo["dayLow"])), cryptoinfo["dayChange"], changepos)
        await event.edit(text)