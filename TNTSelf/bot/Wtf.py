from TNTSelf import client
from .Menus import back_menu


@client.Callback(data="WTF", onlysubs=False)
async def about(event):
    text = (
        "🚀 **TNT Self**\n\n"
        "A Telegram account manager with a collection of useful plugins, tools, and settings.\n\n"
        "Open the Help Center to explore available features and commands."
    )
    await event.edit(text, buttons=back_menu)
