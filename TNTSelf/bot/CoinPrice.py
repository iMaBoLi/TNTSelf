from TNTSelf import client
from .Menus import back_menu

STRINGS = {
    "cprice": """
**{STR} Coins Prices:**\n
**🪙  5 Coin :** ( `10,000T` )
**🪙 10 Coin :** ( `15,000T` )
**🪙 20 Coin :** ( `28,000T` )
**🪙 30 Coin :** ( `40,000T` )
**🪙 60 Coin :** ( `72,000T` )
**🪙 90 Coin :** ( `100,000T` )\n
**⚠️ Each Coin Equals One Day! ⚠️**\n
**{STR} Buy Coins: @TNTSELFMAIN**
""",
}

@client.Callback(data="CoinPrice", onlysubs=False)
async def coinprice(event):
    text = client.getstrings(STRINGS)["cprice"]
    await event.edit(text, buttons=back_menu)
