from TNTSelf import client
from .Menus import back_menu

STRINGS = {
    "buy": """
  **{STR} Coming Soon ...**\n\n
       **@iTsAboliF**
""",
}

@client.Callback(data="BuyCoin", onlysubs=False)
async def buycoin(event):
    text = client.getstrings(STRINGS)["buy"]
    await event.edit(text, buttons=back_menu)
