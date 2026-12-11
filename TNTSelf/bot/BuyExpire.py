from telethon import Button
from TNTSelf import client
from .Menus import back_menu


@client.Callback(data="BuyExpire", onlysubs=False)
async def buyexpire(event):
    admin_id = client.ADMINS[0] if client.ADMINS else None
    text = "🛒 **خرید یا تمدید اعتبار**\n\nبرای خرید اعتبار با مدیر ربات در ارتباط باشید."
    buttons = []
    if admin_id:
        buttons.append([Button.url("ارتباط با مدیر 👤", f"tg://user?id={admin_id}")])
    buttons.extend(back_menu)
    await event.edit(text, buttons=buttons)
