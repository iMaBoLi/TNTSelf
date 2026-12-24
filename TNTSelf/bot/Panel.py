from TNTSelf.compat import Button

from TNTSelf import client
from TNTSelf.functions.strings import themed


async def _command_center(event, edit=False):
    admin = int(event.sender_id or 0) in client.ADMINS
    lines = [
        "╭━━━〔 ✦ TNT SELF ・ COMMAND CENTER 〕━━━╮",
        "│",
        "│  🚀 /start  — Start And Unlock The Manager",
        "│  🆔 /id  — Show Your Telegram ID",
        "│  ⚙️ /setting  — Time-zone Settings",
        "│  🎟 /redeem  — Use A Gift Or Discount Code",
        "│  ⌘ /commands  — Open This Command Panel",
    ]
    if admin:
        lines += ["│  🛡 /panel  — Admin Console", "│  💾 /backup  — Full Backup", "│  📥 /restore  — Restore A Replied Backup", "│  ♻️ /reload  — Reload Bot Modules", "│  👤 /user  — User Management"]
    lines += ["│", "╰━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╯", "", "🔐 Administrative Commands Are Visible To Admins Only."]
    buttons = []
    if admin:
        buttons.append([Button.inline("🛠 Open Admin Console", data="OpenAdminPanel", color="red")])
    buttons.append([Button.inline("📘 Help Center", data="UsersHelp")])
    buttons.append([Button.inline("↩️ Back", data="BackBotMenu")])
    text = "\n".join(lines)
    if edit:
        await event.edit(themed(text), buttons=buttons)
    else:
        await event.reply(themed(text), buttons=buttons)


@client.BotCommand(pattern=r"/commands")
async def bot_commands_command(event):
    await _command_center(event, edit=False)


@client.Callback(data="BotCommands", onlysubs=False)
async def bot_commands(event):
    await _command_center(event, edit=True)
