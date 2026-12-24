from TNTSelf.compat import Button
from TNTSelf import client
from .common import trial_for, user_data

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
        [
            Button.inline("🎟 Redeem Code", data="SH:redeem", color="green"),
            Button.inline("🤝 Invite Friends", data="SH:invite", color="blue"),
        ],
        [Button.inline("🎫 Support Ticket", data="SH:support", color="blue")],
        [Button.inline(f"🕒 Remaining: {convert_expire(expires)}", data="BotEmpty:expire", color="blue")],
    ]
    trial = trial_for(user_id)
    if trial:
        menu.insert(3, [Button.inline(f"🧪 Free Trial ( {convert_expire(trial)} )", data="BUY:trial", color="green")])
    if int(user_id) in client.ADMINS:
        menu.append([Button.inline("🛡 Admin Console", data="OpenAdminPanel", color="red")])
    if running:
        menu.extend([
            [Button.inline(SEPARATOR, data="BotEmpty:separator")],
            [
                Button.inline("🟢 Self Is Running", data="BotEmpty:active", color="green"),
                Button.inline("🗑 Remove Self", data="UninstallSelf", color="red"),
            ],
        ])
    elif expires > 0 or int(user_id) in client.ADMINS:
        menu.extend([
            [Button.inline(SEPARATOR, data="BotEmpty:separator")],
            [Button.inline("📦 Install / Start Self", data="InstallSelf", color="green")],
        ])
    return menu


def setting_menu(user_id):
    return [[Button.inline("🌐 Time Zone", data=f"SetRegion:{user_id}")]]


def back_menu(user_id=None):
    return [[Button.inline("↩️ Back", data="BackBotMenu", color="red")]]


@client.Callback(data=r"BotEmpty:(.*)", onlysubs=False)
async def empty(event):
    await event.answer("ℹ️ This Button Displays Status Information Only.", show_alert=True)
