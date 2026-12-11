from telethon import Button
from TNTSelf import client
from .Menus import back_menu


@client.Callback(data="ExpirePrice", onlysubs=False)
async def expireprices(event):
    text = (
        "💎 **TNT Self Subscription Plans**\n\n"
        "Prices and subscription periods may change. For the latest plans and to place an order, "
        "contact the administrator through the “Buy / Renew” section."
    )
    await event.edit(text, buttons=back_menu)
