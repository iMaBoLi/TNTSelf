from TNTSelf import client
from .Menus import back_menu

STRINGS = {
    "expireprice": """
**{STR} Expire Prices:**\n
┄┄┄•✾•┄┄┄\n
**> [ 1 ] Month :** ( `30,000 T` )\n
**> [ 2 ] Month :** ( `55,000 T` )\n
**> [ 3 ] Month :** ( `80,000 T` )\n
**> [ 4 ] Month :** ( `100,000 T` )\n
**> [ 6 ] Month :** ( `120,000 T` )\n
┄┄┄•✾•┄┄┄\n
**⚠️ Please Visit The Expire Purchase Section For Buy Expires!**
""",
}

@client.Callback(data="ExpirePrice", onlysubs=False)
async def expireprices(event):
    text = client.getstrings(STRINGS)["expireprice"]
    await event.edit(text, buttons=back_menu)
