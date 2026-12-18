from TNTSelf.compat import Button
from TNTSelf import client
from .Menus import back_menu
from .common import bot_settings


@client.Callback(data="ExpirePrice", onlysubs=False)
async def expireprices(event):
    text = "💎 **TNT Self Subscription Plans**\n\nPrices and subscription periods may change. For the latest plans and to place an order, contact the administrator through the “Buy / Renew” section."
    custom = bot_settings().get("prices_text")
    if custom:
        text = "💎 **TNT Self Subscription Plans**\n\n" + custom
    await event.edit(text, buttons=back_menu(event.sender_id))
