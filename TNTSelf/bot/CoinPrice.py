from TNTSelf import client
from .Menus import back_menu

STRINGS = {
    "cprice": """
**{STR} Coins Prices:**\n\n
**🪙  5 :** ( `10,000T` )
**🪙 10 :** ( `15,000T` )
**🪙 20 :** ( `28,000T` )
**🪙 30 :** ( `40,000T` )
**🪙 60 :** ( `72,000T` )
**🪙 90 :** ( `100,000T` )
""",
}

@client.Callback(data="CoinPrice", onlysubs=False)
async def coinprice(event):
    text = client.getstrings(STRINGS)["cprice"]
    await event.edit(text, buttons=back_menu)
