from TNTSelf import client
from telethon import types, Button
from .Menus import panel_menu, deep_json_parse, convert_expire
import json
import os

STRINGS = {
    "panel": "**{STR} Welcome To TNTSelf Manager Panel!**",
    "selfs": "**{STR} The Selfs Information File!**",
    "db": "**{STR} The Database File!**",
    "favcmds": "**{STR} The Favorite Commands In TNTSelf:**\n\n`{}`",
}

@client.BotCommand(pattern="/panel", onlyadmins=True)
async def botpanel(event):
    text = client.getstrings(STRINGS)["panel"]
    buttons = panel_menu()
    await event.reply(text, buttons=buttons)

@client.Callback(data=r"GetSELFS", onlysubs=False)
async def getselfs(event):
    data = client.DB.cache
    data = deep_json_parse(data)
    data = json.dumps(data, indent=4, ensure_ascii=False)
    file = client.MAINPATH + "SELFS.json"
    with open(file, "w") as f:
        f.write(str(data))
    text = client.getstrings(STRINGS)["selfs"]
    await event.reply(text, file=file)
    os.remove(file)
    
@client.Callback(data=r"GetDATABASE", onlysubs=False)
async def getselfdb(event):
    data = client.DB.export_db()
    data = json.dumps(data, indent=4, ensure_ascii=False)
    file = client.MAINPATH + "DATABASE.json"
    with open(file, "w") as f:
        f.write(str(data))
    text = client.getstrings(STRINGS)["db"]
    await event.reply(text, file=file)
    os.remove(file)

@client.Callback(data=r"GetFAVCMDS", onlysubs=False)
async def getfavcmds(event):
    data = client.COMMANDS
    topcmds = "\n".join(
        item[1]["command"]
        for item in sorted(data.items(), key=lambda x: x[1]["count"], reverse=True)[:20]
    )
    text = client.getstrings(STRINGS)["favcmds"].format(topcmds)
    await event.reply(text)
    