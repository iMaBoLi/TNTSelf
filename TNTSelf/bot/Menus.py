from telethon import Button
from TNTSelf import client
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
    menu = [
        [Button.inline("🚀 About TNT Self", data="WTF", color="blue")],
        [Button.inline("⌘ Command Center", data="BotCommands", color="blue")],
        [
            Button.inline("📘 Help Center", data="UsersHelp", color="blue"),
            Button.inline("💎 Plans & Pricing", data="ExpirePrice", color="blue"),
        ],
        [Button.inline("🛒 Buy / Renew", data="BuyExpire", color="green")],
        [Button.inline(f"🕒 Remaining: {convert_expire(expires)}", data="BotEmpty:expire", color="blue")],
    ]
    if int(user_id) in client.ADMINS:
        menu.append([Button.inline("🛡 Admin Console", data="OpenAdminPanel", color="red")])
    if running:
        menu.extend([
            [Button.inline(SEPARATOR, data="BotEmpty:separator")],
            [
                Button.inline("🟢 Self is Running", data="BotEmpty:active", color="green"),
                Button.inline("🗑 Remove Self", data="UninstallSelf", color="red"),
            ],
        ])
    elif expires > 0 or int(user_id) in client.ADMINS:
        menu.extend([
            [Button.inline(SEPARATOR, data="BotEmpty:separator")],
            [Button.inline("📦 Install / Start Self", data="InstallSelf", color="green")],
        ])
    return menu


def user_menu(user_id):
    data = user_data(user_id)
    running = bool(data.get("Runned"))
    menu = [
        [Button.inline(f"🕒 Remaining: {convert_expire(data.get('Expires', 0))}", data="BotEmpty:expire")],
        [Button.inline(f"⚙️ Status: {'Running' if running else 'Stopped'}", data="BotEmpty:running")],
        [Button.inline(SEPARATOR, data="BotEmpty:separator")],
        [
            Button.inline("➕ Add Time", data=f"AddExpire:{user_id}"),
            Button.inline("➖ Remove Time", data=f"DelExpire:{user_id}"),
        ],
        [Button.inline("📊 Account Details", data=f"SelfInfo:{user_id}")],
    ]
    if running:
        menu.append([Button.inline("🗑 Remove Self", data=f"UninstallUserSelf:{user_id}", color="red")])
    return menu


def setting_menu(user_id):
    return [[Button.inline("🌐 Time Zone", data=f"SetRegion:{user_id}")]]


def back_menu(user_id=None):
    return [[Button.inline("↩️ Back", data="BackBotMenu", color="red")]]


def selfinfo_menu(user_id):
    return [
        [Button.inline("🔐 User Session", data=f"GetSessionString:{user_id}")],
        [Button.inline("🤖 Custom Bot Session", data=f"GetBotSessionString:{user_id}")],
        [Button.inline("⭐ Top Commands", data=f"GetFavCmds:{user_id}")],
        [Button.inline("🗂 User Database", data=f"GetSelfDB:{user_id}")],
    ]


def panel_menu(user_id=None):
    return [
        [Button.inline("👥 Users & Sessions", data="GetSELFS")],
        [Button.inline("🗂 Database Export", data="GetDATABASE")],
        [Button.inline("⭐ Popular Commands", data="GetFAVCMDS")],
    ]


@client.Callback(data=r"BotEmpty:(.*)", onlysubs=False)
async def empty(event):
    await event.answer("ℹ️ This button displays status information only.", alert=True)
