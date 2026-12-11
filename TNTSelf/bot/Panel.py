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
    await event.reply(client.getstrings(STRINGS)["panel"], buttons=panel_menu())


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
