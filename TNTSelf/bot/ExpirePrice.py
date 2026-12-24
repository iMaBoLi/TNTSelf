from TNTSelf.compat import Button
from TNTSelf import client
from .Menus import back_menu
from .common import bot_settings


@client.Callback(data="ExpirePrice", onlysubs=False)
async def expireprices(event):
    text = "**֍ TNT Self Subscription Plans**\n\nPrices And Subscription Periods May Change. For The Latest Plans And To Place An Order, Contact The Administrator Through The “Buy / Renew” Section."
    custom = bot_settings().get("prices_text")
    if custom:
        text = "**֍ TNT Self Subscription Plans**\n\n" + custom
    await event.edit(text, buttons=back_menu(event.sender_id))
