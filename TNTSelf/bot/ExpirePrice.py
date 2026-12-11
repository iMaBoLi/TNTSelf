from telethon import Button
from TNTSelf import client
from .Menus import back_menu


@client.Callback(data="ExpirePrice", onlysubs=False)
async def expireprices(event):
    text = (
        "💎 **تعرفه‌های اعتبار TNT Self**\n\n"
        "قیمت و مدت اعتبار ممکن است تغییر کند. برای دریافت تعرفهٔ به‌روز و ثبت سفارش، "
        "از بخش «خرید اعتبار» با مدیر در ارتباط باشید."
    )
    await event.edit(text, buttons=back_menu)
