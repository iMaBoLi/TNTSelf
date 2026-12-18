from TNTSelf.compat import Button
from TNTSelf import client
from .Menus import back_menu
from .common import bot_settings


@client.Callback(data="BuyExpire", onlysubs=False)
async def buyexpire(event):
    admin_id = client.ADMINS[0] if client.ADMINS else None
    text = "🛒 **Buy or Renew Subscription**\n\nContact the administrator to purchase or renew your subscription."
    buttons = []
    support = (bot_settings().get("support") or "").strip().lstrip("@")
    if support:
        buttons.append([Button.url("Contact Support 👤", f"https://t.me/{support}")])
    elif admin_id:
        buttons.append([Button.url("Contact Admin 👤", f"tg://user?id={admin_id}")])
    buttons.extend(back_menu(event.sender_id))
    await event.edit(text, buttons=buttons)
