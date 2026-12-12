from telethon import Button
import json
import tempfile
from pathlib import Path

from TNTSelf import client
from .Menus import panel_menu
from .common import redact_sensitive


STRINGS = {
    "panel": "🛠 **TNT Self Admin Panel**\n\nChoose an option below.",
    "selfs": "👤 **User data export is ready.**",
    "db": "🗂 **Database export is ready.**",
    "favcmds": "⭐ **Popular Commands:**\n\n{commands}",
}


def _redact(value, key=""):
    return redact_sensitive(value, key)


async def _send_json(event, filename, data, caption):
    content = json.dumps(_redact(data), ensure_ascii=False, indent=2)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".json", delete=False) as stream:
        stream.write(content)
        path = Path(stream.name)
    try:
        await event.respond(caption, file=str(path))
    finally:
        path.unlink(missing_ok=True)


@client.BotCommand(pattern=r"/panel", onlyadmins=True)
async def botpanel(event):
    await event.reply(client.getstrings(STRINGS)["panel"], buttons=panel_menu(event.sender_id))


@client.Callback(data="GetSELFS", onlysubs=False, onlyadmins=True)
async def getselfs(event):
    data = client.DB.export_db()
    await _send_json(event, "users.json", data, client.getstrings(STRINGS)["selfs"])


@client.Callback(data="GetDATABASE", onlysubs=False, onlyadmins=True)
async def getdatabase(event):
    data = client.DB.export_db()
    await _send_json(event, "database.json", data, client.getstrings(STRINGS)["db"])


@client.Callback(data="GetFAVCMDS", onlysubs=False, onlyadmins=True)
async def getfavcmds(event):
    commands = sorted(
        client.COMMANDS.values(),
        key=lambda item: int(item.get("count", 0)),
        reverse=True,
    )[:20]
    text = "\n".join(item.get("command", "") for item in commands if item.get("command"))
    await event.respond(client.getstrings(STRINGS)["favcmds"].format(
        commands=text or "No commands have been recorded yet."
    ))


async def _command_center(event, edit=False):
    from TNTSelf.functions.i18n import get_language
    user_id = int(event.sender_id or 0)
    language = get_language("bot", user_id=user_id, global_db=client.DB)
    admin = user_id in client.ADMINS
    if language == "fa":
        lines = [
            "╭━━━〔 ✦ TNT SELF ・ COMMAND CENTER 〕━━━╮",
            "│",
            "│  🚀 /start  — شروع و ورود به ربات",
            "│  🆔 /id  — نمایش شناسه تلگرام",
            "│  ⚙️ /setting  — تنظیمات زبان و منطقه زمانی",
            "│  ⌘ /commands  — نمایش این پنل",
        ]
        if admin:
            lines += ["│  🛡 /panel  — پنل مدیریت و خروجی دیتابیس", "│  ♻️ /reload  — بارگذاری مجدد پلاگین‌ها", "│  👤 /user  — مدیریت کاربران"]
        lines += ["│", "╰━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╯", "", "🔐 دستورات مدیریتی فقط برای مدیران نمایش داده می‌شوند."]
        back, admin_label = "↩️ بازگشت", "🛠 باز کردن پنل مدیریت"
    else:
        lines = [
            "╭━━━〔 ✦ TNT SELF ・ COMMAND CENTER 〕━━━╮",
            "│",
            "│  🚀 /start  — Start and unlock the manager",
            "│  🆔 /id  — Show your Telegram ID",
            "│  ⚙️ /setting  — Language and time-zone settings",
            "│  ⌘ /commands  — Open this command panel",
        ]
        if admin:
            lines += ["│  🛡 /panel  — Admin panel and database exports", "│  ♻️ /reload  — Reload bot modules", "│  👤 /user  — User management"]
        lines += ["│", "╰━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╯", "", "🔐 Administrative commands are visible to admins only."]
        back, admin_label = "↩️ Back", "🛠 Open Admin Console"
    buttons = []
    if admin:
        buttons.append([Button.inline(admin_label, data="OpenAdminPanel", color="red")])
    buttons.append([Button.inline("📘 Help Center" if language == "en" else "📘 مرکز راهنما", data="UsersHelp")])
    buttons.append([Button.inline(back, data="BackBotMenu")])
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


@client.Callback(data="OpenAdminPanel", onlysubs=False, onlyadmins=True)
async def open_admin_panel(event):
    from .Menus import panel_menu
    from TNTSelf.functions.i18n import get_language
    language = get_language("bot", user_id=event.sender_id, global_db=client.DB)
    title = "🛡 **TNT SELF ・ ADMIN CONSOLE**\n\nدسترسی مدیریتی تأیید شد." if language == "fa" else "🛡 **TNT SELF ・ ADMIN CONSOLE**\n\nAdministrator access verified."
    await event.edit(title, buttons=panel_menu(event.sender_id) + [[Button.inline("↩️ بازگشت" if language == "fa" else "↩️ Back", data="BackBotMenu")]])
