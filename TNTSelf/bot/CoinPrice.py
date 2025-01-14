from TNTSelf import client
from .Menus import back_menu

STRINGS = {
    "cprice": "**{STR} Coming Soon ...**",
}

@client.Callback(data="CoinPrice", onlysubs=False)
async def coinprice(event):
    text = client.getstrings(STRINGS)["cprice"]
    await event.edit(text, buttons=back_menu)
