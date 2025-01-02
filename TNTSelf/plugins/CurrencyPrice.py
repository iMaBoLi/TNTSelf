from TNTSelf import client
import requests
import json

__INFO__ = {
    "Category": "Tools",
    "Name": "Currency",
    "Info": {
        "Help": "To Get Digital Currency Prices!",
        "Commands": {
            "{CMD}GPrices": {
                "Help": "To Get Trends Prices",
            },
            "{CMD}GPrice <Arz>": {
                "Help": "To Get Currency Price",
                "Input": {
                    "<Arz>": "Currency ShortName",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "notarz": "**{STR} The Digital Currency** ( `{}` ) **Is Not Found!**",
    "notres": "**{STR} Error Get Digital Currency Price!**\n**{STR} Error:** ( `{}` )",
    "arzprice": "**{STR} Digital Currency:** ( `{}` )\n\n**• Price:** ( `{:,}` ﷼ )\n**• USDT Price:** ( `{:,}$` )\n**• High Price:** (  `{:,}` ﷼ )\n**• Low Price:** ( `{:,}` ﷼ )\n\n**• Change:** ( `{}%` `{}` )",
    "bestprice": "**{STR} Best Currency Prices:**\n\n",
    "bestarz": "  **• Name:** ( `{}` )\n**     - Price:** ( `{:,}` ﷼ )\n**     - USDT Price:** ( `{:,}$` )\n**     - High Price:** (  `{:,}` ﷼ )\n**     - Low Price:** ( `{:,}` ﷼ )\n**     - Change:** ( `{}%` `{}` )\n\n",
}

headers = requests.utils.default_headers()
headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/56.0.2924.87 Safari/537.36"

@client.Command(command="GPrice ?(.*)?")
async def currencyprice(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1)
    if query:
        srccur = query.lower().replace(" ", "%20")
        link = f"https://api.nobitex.ir/market/stats?srcCurrency={srccur}&dstCurrency=rls"
        result = await client.functions.request(link, headers=headers)
        result = json.loads(result)
        if result["status"] == "ok":
            curinfo = result["stats"][f"{srccur}-rls"]
            changepos = str(curinfo["dayChange"])
            changepos = "🔴" if changepos.startswith("-") else ("🟢" if changepos != "0" else "⚪️")
            text = client.getstrings(STRINGS)["arzprice"].format(query, int(curinfo["latest"]), int(result["global"]["binance"][srccur]), int(curinfo["dayHigh"]), int(curinfo["dayLow"]), curinfo["dayChange"], changepos)
            await event.edit(text)
        elif result["status"] == "failed":
            if result["code"] == "InvalidCurrency":
                return await event.edit(client.getstrings(STRINGS)["notarz"].format(query))
            else:
                error = result["message"].title()
                return await event.edit(client.getstrings(STRINGS)["notres"].format(error))
    else:
        BESTCURS = "btc,eth,trx,bnb,doge,xrp,bch"
        link = f"https://api.nobitex.ir/market/stats?srcCurrency={BESTCURS}&dstCurrency=rls"
        result = await client.functions.request(link, headers=headers)
        result = json.loads(result)
        text = client.getstrings(STRINGS)["bestprice"]
        for cur in result["stats"]:
            curname = cur.split("-")[0]
            curinfo = result["stats"][cur]
            changepos = str(curinfo["dayChange"])
            changepos = "🔴" if changepos.startswith("-") else ("🟢" if changepos != "0" else "⚪️")
            single = client.getstrings(STRINGS)["bestarz"]
            text += single.format(curname, int(curinfo["latest"]), int(result["global"]["binance"][curname]), int(curinfo["dayHigh"]), int(curinfo["dayLow"]), curinfo["dayChange"], changepos)
        await event.edit(text)