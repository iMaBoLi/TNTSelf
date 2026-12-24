from TNTSelf.compat import Button
from TNTSelf.compat import Button
from TNTSelf import client
from .Menus import back_menu
from .common import bot_settings
from .Store import active_plans, money


@client.Callback(data="ExpirePrice", onlysubs=False)
async def expireprices(event):
    text = "**֍ TNT Self Subscription Plans**\n\nPrices And Subscription Periods May Change. For The Latest Plans And To Place An Order, Contact The Administrator Through The “Buy / Renew” Section."
    custom = bot_settings().get("prices_text")
    if custom:
        text = "**֍ TNT Self Subscription Plans**\n\n" + custom
    buttons = back_menu(event.sender_id)
    listed = active_plans()
    if listed:
        rows = "\n".join(f"**• {p['title']}** - `{p['days']}` Days - `{money(p['price'])}`" for _, p in listed)
        text = "**֍ TNT Self Subscription Plans**\n\n" + rows + (f"\n\n{custom}" if custom else "")
        buttons = [[Button.inline("🛒 Buy / Renew", data="BuyExpire", color="green")]] + buttons
    await event.edit(text, buttons=buttons)
