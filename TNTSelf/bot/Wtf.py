from TNTSelf import client
from .Menus import back_menu
from TNTSelf.functions.i18n import localize_bot_text


@client.Callback(data="WTF", onlysubs=False)
async def about(event):
    text = localize_bot_text("🚀 **TNT Self**\n\nA Telegram account manager with a collection of useful plugins, tools, and settings.\n\nOpen the Help Center to explore available features and commands.")
    await event.edit(text, buttons=back_menu(event.sender_id))
