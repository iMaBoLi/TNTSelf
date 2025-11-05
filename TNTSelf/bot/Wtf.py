from TNTSelf import client
from .Menus import back_menu

STRINGS = {
    "wtf": "**{STR} Coming Soon . . .**",
}

@client.Callback(data="WTF", onlysubs=False)
async def wtfself(event):
    text = client.getstrings(STRINGS)["wtf"]
    await event.edit(text, buttons=back_menu)
