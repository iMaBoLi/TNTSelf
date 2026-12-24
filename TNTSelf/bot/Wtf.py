from TNTSelf import client
from .Menus import back_menu


@client.Callback(data="WTF", onlysubs=False)
async def about(event):
    text = "**֍ TNT Self**\n\nA Telegram Account Manager With A Collection Of Useful Plugins, Tools, And Settings.\n\nOpen The Help Center To Explore Available Features And Commands."
    await event.edit(text, buttons=back_menu(event.sender_id))
