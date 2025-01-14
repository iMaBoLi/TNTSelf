from TNTSelf import client
from .Menus import back_menu

STRINGS = {
    "buy": """
**{STR} Buy Coins:**\n
        **@TNTSELFMAIN**
""",
}

@client.Callback(data="BuyCoin", onlysubs=False)
async def buycoin(event):
    text = client.getstrings(STRINGS)["buy"]
    await event.edit(text, buttons=back_menu)