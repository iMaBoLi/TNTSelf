from telethon import Button
from TNTSelf import client
from TNTSelf.functions.i18n import get_language, text
from .common import user_data

SEPARATOR = "⊱┈──────╌ ❈ ╌──────┈⊰"


def convert_expire(minutes):
    minutes = max(0, int(minutes or 0))
    days, minutes = divmod(minutes, 1440)
    hours, minutes = divmod(minutes, 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    return " · ".join(parts) if parts else "0m"


def main_menu(user_id):
    data = user_data(user_id)
    expires = max(0, int(data.get("Expires", 0)))
    running = bool(data.get("Runned")) and int(user_id) in client.clients
    lang = get_language("bot", user_id=user_id, global_db=client.DB)
    labels = {
        "en": ["🚀 About TNT Self", "📘 Help Center", "💎 Plans & Pricing", "🛒 Buy / Renew",
               "🕒 Remaining: {}", "🟢 Self is Running", "🗑 Remove Self", "📦 Install / Start Self"],
        "fa": ["🚀 درباره TNT Self", "📘 مرکز راهنما", "💎 پلن‌ها و قیمت‌ها", "🛒 خرید / تمدید",
               "🕒 زمان باقی‌مانده: {}", "🟢 سلف‌بات فعال است", "🗑 حذف سلف‌بات", "📦 نصب / راه‌اندازی سلف‌بات"],
    }
    label = labels[lang]
    menu = [
        [Button.inline(label[0], data="WTF", color="blue")],\n        [Button.inline("⌘ مرکز دستورات" if lang == "fa" else "⌘ Command Center", data="BotCommands", color="blue")],
        [
            Button.inline(label[1], data="UsersHelp", color="blue"),
            Button.inline(label[2], data="ExpirePrice", color="blue"),
        ],
        [Button.inline(label[3], data="BuyExpire", color="green")],
        [Button.inline(label[4].format(convert_expire(expires)), data="BotEmpty:expire", color="blue")],
    ]
    if int(user_id) in client.ADMINS:
        menu.append([Button.inline("🛡 پنل مدیریت" if lang == "fa" else "🛡 Admin Console", data="OpenAdminPanel", color="red")])
    if running:
        menu.extend([
            [Button.inline(SEPARATOR, data="BotEmpty:separator")],
            [
                Button.inline(label[5], data="BotEmpty:active", color="green"),
                Button.inline(label[6], data="UninstallSelf", color="red"),
            ],
        ])
    elif expires > 0 or int(user_id) in client.ADMINS:
        menu.extend([
            [Button.inline(SEPARATOR, data="BotEmpty:separator")],
            [Button.inline(label[7], data="InstallSelf", color="green")],
        ])
    return menu


def user_menu(user_id):
    data = user_data(user_id)
    running = bool(data.get("Runned"))
    lang = get_language("bot", user_id=user_id, global_db=client.DB)
    labels = {
        "en": ["🕒 Remaining: {}", "⚙️ Status: {}", "Running", "Stopped", "➕ Add Time",
               "➖ Remove Time", "📊 Account Details", "🗑 Remove Self"],
        "fa": ["🕒 زمان باقی‌مانده: {}", "⚙️ وضعیت: {}", "فعال", "متوقف", "➕ افزودن زمان",
               "➖ کاهش زمان", "📊 جزئیات حساب", "🗑 حذف سلف‌بات"],
    }
    label = labels[lang]
    menu = [
        [Button.inline(label[0].format(convert_expire(data.get("Expires", 0))), data="BotEmpty:expire")],
        [Button.inline(label[1].format(label[2] if running else label[3]), data="BotEmpty:running")],
        [Button.inline(SEPARATOR, data="BotEmpty:separator")],
        [
            Button.inline(label[4], data=f"AddExpire:{user_id}"),
            Button.inline(label[5], data=f"DelExpire:{user_id}"),
        ],
        [Button.inline(label[6], data=f"SelfInfo:{user_id}")],
    ]
    if running:
        menu.append([Button.inline(label[7], data=f"UninstallUserSelf:{user_id}", color="red")])
    return menu


def setting_menu(user_id, language=None):
    language = language or get_language("bot", user_id=user_id, global_db=client.DB)
    labels = {
        "en": ["🌐 Manager Bot Language", "👤 Self Account Language", "🌐 Time Zone"],
        "fa": ["🌐 زبان ربات مدیریتی", "👤 زبان سلف‌بات", "🌐 منطقه زمانی"],
    }[language]
    return [
        [Button.inline(labels[0], data=f"SetLanguage:bot:{user_id}")],
        [Button.inline(labels[1], data=f"SetLanguage:self:{user_id}")],
        [Button.inline(labels[2], data=f"SetRegion:{user_id}")],
    ]


def back_menu(user_id=None):
    language = get_language("bot", user_id=user_id, global_db=client.DB)
    label = "↩️ Back" if language == "en" else "↩️ بازگشت"
    return [[Button.inline(label, data="BackBotMenu", color="red")]]


def selfinfo_menu(user_id):
    language = get_language("bot", user_id=user_id, global_db=client.DB)
    labels = ["🔐 سشن کاربر", "🤖 سشن ربات اختصاصی", "⭐ دستورهای برتر", "🗂 دیتابیس کاربر"] if language == "fa" else ["🔐 User Session", "🤖 Custom Bot Session", "⭐ Top Commands", "🗂 User Database"]
    return [
        [Button.inline(labels[0], data=f"GetSessionString:{user_id}")],
        [Button.inline(labels[1], data=f"GetBotSessionString:{user_id}")],
        [Button.inline(labels[2], data=f"GetFavCmds:{user_id}")],
        [Button.inline(labels[3], data=f"GetSelfDB:{user_id}")],
    ]


def panel_menu(user_id=None):
    language = get_language("bot", user_id=user_id, global_db=client.DB)
    if language == "fa":
        labels = ["👥 کاربران و نشست‌ها", "🗂 خروجی دیتابیس", "⭐ دستورهای پرکاربرد"]
    else:
        labels = ["👥 Users & Sessions", "🗂 Database Export", "⭐ Popular Commands"]
    return [
        [Button.inline(labels[0], data="GetSELFS")],
        [Button.inline(labels[1], data="GetDATABASE")],
        [Button.inline(labels[2], data="GetFAVCMDS")],
    ]


@client.Callback(data=r"BotEmpty:(.*)", onlysubs=False)
async def empty(event):
    user_id = int(event.sender_id or 0)
    lang = get_language("bot", user_id=user_id, global_db=client.DB)
    message = ("ℹ️ This button displays status information only." if lang == "en"
               else "ℹ️ این دکمه فقط برای نمایش وضعیت است.")
    await event.answer(message, alert=True)
