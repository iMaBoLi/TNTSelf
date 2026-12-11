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
               "🕒 Remaining: {}", "🟢 Self is Running", "🗑 Remove Self", "📦 Install / Start Self", "🔑 Install with Session"],
        "fa": ["🚀 درباره TNT Self", "📘 مرکز راهنما", "💎 پلن‌ها و قیمت‌ها", "🛒 خرید / تمدید",
               "🕒 زمان باقی‌مانده: {}", "🟢 سلف‌بات فعال است", "🗑 حذف سلف‌بات", "📦 نصب / راه‌اندازی سلف‌بات", "🔑 نصب با سشن"],
    }
    label = labels[lang]
    menu = [
        [Button.inline(label[0], data="WTF", color="blue")],
        [
            Button.inline(label[1], data="UsersHelp", color="blue"),
            Button.inline(label[2], data="ExpirePrice", color="blue"),
        ],
        [Button.inline(label[3], data="BuyExpire", color="green")],
        [Button.inline(label[4].format(convert_expire(expires)), data="BotEmpty:expire", color="blue")],
    ]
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
            [Button.inline(label[8], data="InstallWithSession", color="blue")],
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
    return [
        [Button.inline("🔐 User Session", data=f"GetSessionString:{user_id}")],
        [Button.inline("🤖 Custom Bot Session", data=f"GetBotSessionString:{user_id}")],
        [Button.inline("⭐ Top Commands", data=f"GetFavCmds:{user_id}")],
        [Button.inline("🗂 User Database", data=f"GetSelfDB:{user_id}")],
    ]


def panel_menu():
    return [
        [Button.inline("👥 Users & Sessions", data="GetSELFS")],
        [Button.inline("🗂 Database Export", data="GetDATABASE")],
        [Button.inline("⭐ Popular Commands", data="GetFAVCMDS")],
    ]


@client.Callback(data=r"BotEmpty:(.*)", onlysubs=False)
async def empty(event):
    user_id = int(event.sender_id or 0)
    lang = get_language("bot", user_id=user_id, global_db=client.DB)
    message = ("ℹ️ This button displays status information only." if lang == "en"
               else "ℹ️ این دکمه فقط برای نمایش وضعیت است.")
    await event.answer(message, alert=True)
