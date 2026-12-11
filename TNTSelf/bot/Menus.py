from telethon import Button
from TNTSelf import client
from .common import user_data

SEPARATOR = "┈━━══━━┈"


def convert_expire(minutes):
    minutes = max(0, int(minutes or 0))
    days, minutes = divmod(minutes, 1440)
    hours, minutes = divmod(minutes, 60)
    parts = []
    if days:
        parts.append(f"{days} روز")
    if hours:
        parts.append(f"{hours} ساعت")
    if minutes:
        parts.append(f"{minutes} دقیقه")
    return " | ".join(parts) if parts else "۰ دقیقه"


def main_menu(user_id):
    data = user_data(user_id)
    expires = max(0, int(data.get("Expires", 0)))
    running = bool(data.get("Runned")) and int(user_id) in client.clients
    menu = [
        [Button.inline("🤨 درباره TNT Self", data="WTF", color="blue")],
        [Button.inline("📘 راهنمای سلف", data="UsersHelp", color="blue"),
         Button.inline("💎 تعرفه‌ها", data="ExpirePrice", color="blue")],
        [Button.inline("🛒 خرید اعتبار", data="BuyExpire", color="green")],
        [Button.inline(f"🕒 اعتبار: {convert_expire(expires)}", data="BotEmpty:expire", color="blue")],
    ]
    if running:
        menu.extend([
            [Button.inline(SEPARATOR, data="BotEmpty:separator")],
            [Button.inline("✅ سلف فعال است", data="BotEmpty:active", color="green"),
             Button.inline("❌ حذف سلف", data="UninstallSelf", color="red")],
        ])
    elif expires > 0:
        menu.extend([
            [Button.inline(SEPARATOR, data="BotEmpty:separator")],
            [Button.inline("📦 نصب / راه‌اندازی سلف", data="InstallSelf", color="green")],
        ])
    return menu


def user_menu(user_id):
    data = user_data(user_id)
    running = bool(data.get("Runned"))
    menu = [
        [Button.inline(f"🕒 اعتبار: {convert_expire(data.get('Expires', 0))}", data="BotEmpty:expire")],
        [Button.inline(f"⚙️ وضعیت اجرا: {'فعال' if running else 'غیرفعال'}", data="BotEmpty:running")],
        [Button.inline(SEPARATOR, data="BotEmpty:separator")],
        [Button.inline("➕ افزایش اعتبار", data=f"AddExpire:{user_id}"),
         Button.inline("➖ کاهش اعتبار", data=f"DelExpire:{user_id}")],
        [Button.inline("📊 اطلاعات حساب", data=f"SelfInfo:{user_id}")],
    ]
    if running:
        menu.append([Button.inline("🚫 حذف سلف", data=f"UninstallUserSelf:{user_id}", color="red")])
    return menu


back_menu = [[Button.inline("↩️ بازگشت", data="BackBotMenu", color="red")]]


def selfinfo_menu(user_id):
    return [
        [Button.inline("🔐 سشن حساب", data=f"GetSessionString:{user_id}")],
        [Button.inline("🤖 سشن ربات اختصاصی", data=f"GetBotSessionString:{user_id}")],
        [Button.inline("⭐ دستورات پرکاربرد", data=f"GetFavCmds:{user_id}")],
        [Button.inline("🗂 دیتابیس سلف", data=f"GetSelfDB:{user_id}")],
    ]


def panel_menu():
    return [
        [Button.inline("👤 کاربران و سلف‌ها", data="GetSELFS")],
        [Button.inline("🧩 خروجی دیتابیس", data="GetDATABASE")],
        [Button.inline("⭐ دستورات پرکاربرد", data="GetFAVCMDS")],
    ]


def setting_menu(user_id):
    return [[Button.inline("🌐 منطقه زمانی", data=f"SetRegion:{user_id}")]]


@client.Callback(data=r"BotEmpty:(.*)", onlysubs=False)
async def empty(event):
    await event.answer("این گزینه صرفاً برای نمایش وضعیت است.", alert=True)
