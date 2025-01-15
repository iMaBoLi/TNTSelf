from TNTSelf import client
from .Menus import back_menu

STRINGS = {
    "cprice": """
**{STR} Coins Prices:**\n
**🪙  5 Coin :** ( `7,000T` )
**🪙 10 Coin :** ( `11,000T` )
**🪙 20 Coin :** ( `23,000T` )
**🪙 30 Coin :** ( `30,000T` )
**🪙 60 Coin :** ( `57,000T` )
**🪙 90 Coin :** ( `75,000T` )\n
**⚠️ Each Coin Equals One Day! ⚠️**\n
**{STR} Buy Coins: @iTsAboliF**
""",
}

@client.Callback(data="CoinPrice", onlysubs=False)
async def coinprice(event):
    text = client.getstrings(STRINGS)["cprice"]
    await event.edit(text, buttons=back_menu)
