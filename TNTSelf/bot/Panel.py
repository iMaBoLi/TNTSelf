from TNTSelf.compat import Button

from TNTSelf import client


async def _command_center(event, edit=False):
    admin = int(event.sender_id or 0) in client.ADMINS
    lines = [
        "╭━━━〔 ✦ TNT SELF ・ COMMAND CENTER 〕━━━╮",
        "│",
        "│  🚀 /start  — Start and unlock the manager",
        "│  🆔 /id  — Show your Telegram ID",
        "│  ⚙️ /setting  — Time-zone settings",
        "│  ⌘ /commands  — Open this command panel",
    ]
    if admin:
        lines += ["│  🛡 /panel  — Admin console", "│  ♻️ /reload  — Reload bot modules", "│  👤 /user  — User management"]
    lines += ["│", "╰━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╯", "", "🔐 Administrative commands are visible to admins only."]
    buttons = []
    if admin:
        buttons.append([Button.inline("🛠 Open Admin Console", data="OpenAdminPanel", color="red")])
    buttons.append([Button.inline("📘 Help Center", data="UsersHelp")])
    buttons.append([Button.inline("↩️ Back", data="BackBotMenu")])
    text = "\n".join(lines)
    if edit:
        await event.edit(text, buttons=buttons)
    else:
        await event.reply(text, buttons=buttons)


@client.BotCommand(pattern=r"/commands")
async def bot_commands_command(event):
    await _command_center(event, edit=False)


@client.Callback(data="BotCommands", onlysubs=False)
async def bot_commands(event):
    await _command_center(event, edit=True)
