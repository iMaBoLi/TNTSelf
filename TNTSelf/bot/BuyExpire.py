from telethon import Button
from TNTSelf import client
from .Menus import back_menu
from TNTSelf.functions.i18n import localize_bot_text


@client.Callback(data="BuyExpire", onlysubs=False)
async def buyexpire(event):
    admin_id = client.ADMINS[0] if client.ADMINS else None
    text = localize_bot_text("🛒 **Buy or Renew Subscription**\n\nContact the administrator to purchase or renew your subscription.")
    buttons = []
    if admin_id:
        buttons.append([Button.url("Contact Admin 👤", f"tg://user?id={admin_id}")])
    buttons.extend(back_menu(event.sender_id))
    await event.edit(text, buttons=buttons)
