from TNTSelf import client
from telethon import types, Button
from .Menus import panel_menu, deep_json_parse, convert_expire
import json
import os

STRINGS = {
    "panel": "**{STR} Welcome To TNTSelf Manager Panel!**",
    "db": "**{STR} The Database Fil!**",
}

@client.BotCommand(pattern="/panel", onlyadmins=True)
async def botpanel(event):
    text = client.getstrings(STRINGS)["panel"]
    buttons = panel_menu(userid)
    await event.reply(text, buttons=buttons)

@client.Callback(data=r"GetDATABASE", onlysubs=False)
async def getselfdb(event):
    data = client.DB.cache
    data = deep_json_parse(data)
    data = json.dumps(data, indent=4, ensure_ascii=False)
    file = cluser.PATH + "DATABASE.json"
    with open(file, "w") as f:
        f.write(str(data))
    text = client.getstrings(STRINGS)["db"]
    await event.reply(text, file=file)
    os.remove(file)