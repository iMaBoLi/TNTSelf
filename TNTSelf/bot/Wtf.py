from TNTSelf import client
from .Menus import back_menu


@client.Callback(data="WTF", onlysubs=False)
async def about(event):
    text = (
        "🚀 **TNT Self**\n\n"
        "یک ابزار مدیریت حساب تلگرام با مجموعه‌ای از افزونه‌ها، ابزارها و تنظیمات کاربردی.\n\n"
        "از راهنمای ربات برای مشاهدهٔ قابلیت‌ها و دستورها استفاده کنید."
    )
    await event.edit(text, buttons=back_menu)
