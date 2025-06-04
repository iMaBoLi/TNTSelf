from TNTSelf import client
from telethon import types, Button
from .Menus import user_menu, convert_expire, selfinfo_menu
import json
import os

STRINGS = {
    "user": "**{STR} Welcome To Manage Panel For User:** ( {} - `{}` )",
    "selfinfo": "**{STR} Welcome To Self Information For User:** ( {} - `{}` )",
    "addexpire": "**{STR} User ID:** ( `{}` )\n\n**{STR} Added Expire:** ( `{}` )\n\n**{STR} Expire:** ( `{}` )",
    "delexpire": "**{STR} User ID:** ( `{}` )\n\n**{STR} Deleted Expire:** ( `{}` )\n\n**{STR} Expire:** ( `{}` )",
    "useraddexpire": "**{STR} The** ( `{}` ) **Is Added To Your Expires!**\n**{STR} Expire:** ( `{}` )",
    "userdelexpire": "**{STR} The** ( `{}` ) **From Your Expires Deleted!**\n**{STR} Expire:** ( `{}` )",
    "getid": "**{STR} Send UserId To Get Panel For This User:**",
    "getadd": "**{STR} Send Expires Count To Add For User:** ( `{}` )",
    "getdel": "**{STR} Send Expires Count To Delete Of User:** ( `{}` )",
    "stringses": "**{STR} Session String For User:** ( `{}` )\n\n`{}`",
    "favcmds": "**{STR} Favorite Commands For User:** ( `{}` )\n\n`{}`",
    "selfdb": "**{STR} Self Database For User:** ( `{}` )",
}

@client.BotCommand(pattern="/user", onlyadmins=True)
async def userpanel(event):
    async with client.bot.conversation(event.chat_id) as conv:
        send = await event.respond(client.getstrings(STRINGS)["getid"])
        response = await conv.get_response(send.id)
        userid = int(response.text)
    info = await event.client.get_entity(userid)
    mention = client.functions.mention(info)
    text = client.getstrings(STRINGS)["user"].format(mention, info.id)
    buttons = user_menu(userid)
    await event.reply(text, buttons=buttons)
    
@client.Callback(data=r"AddExpire:(.*)", onlysubs=False)
async def adduexpire(event):
    userid = int(event.data_match.group(1).decode("utf-8"))
    async with client.bot.conversation(event.chat_id) as conv:
        send = await event.respond(client.getstrings(STRINGS)["getadd"].format(userid))
        response = await conv.get_response(send.id)
        count = eval(str(response.text))
    data = client.DB.get_key(userid)
    data["Expires"] += count
    client.DB.set_key(userid, data)
    text = client.getstrings(STRINGS)["addexpire"].format(userid, convert_expire(count), convert_expire(data["Expires"]))
    await event.reply(text)
    text = client.getstrings(STRINGS)["useraddexpire"].format(convert_expire(count), convert_expire(data["Expires"]))
    await client.bot.send_message(userid, text)
    
@client.Callback(data=r"DelExpire:(.*)", onlysubs=False)
async def deluexpire(event):
    userid = int(event.data_match.group(1).decode("utf-8"))
    async with client.bot.conversation(event.chat_id) as conv:
        send = await event.respond(client.getstrings(STRINGS)["getdel"].format(userid))
        response = await conv.get_response(send.id)
        count = eval(str(response.text))
    data = client.DB.get_key(userid)
    data["Expires"] -= count
    if data["Expires"] < 0:
        data["Expires"] = 0
    client.DB.set_key(userid, data)
    text = client.getstrings(STRINGS)["delexpire"].format(userid, convert_expire(count), convert_expire(data["Expires"]))
    await event.reply(text)
    text = client.getstrings(STRINGS)["userdelexpire"].format(convert_expire(count), convert_expire(data["Expires"]))
    await client.bot.send_message(userid, text)

@client.Callback(data=r"SelfInfo:(.*)", onlysubs=False)
async def seffsinfo(event):
    userid = int(event.data_match.group(1).decode("utf-8"))
    info = await event.client.get_entity(userid)
    mention = client.functions.mention(info)
    text = client.getstrings(STRINGS)["selfinfo"].format(mention, info.id)
    buttons = selfinfo_menu(userid)
    await event.reply(text, buttons=buttons)
    
@client.Callback(data=r"GetSessionString:(.*)", onlysubs=False)
async def getstringses(event):
    userid = int(event.data_match.group(1).decode("utf-8"))
    SESDIR = "../config.json"
    SESFILE = open(SESDIR, "r").read()
    SESSIONS = eval(SESFILE)
    stringses = SESSIONS[f"User-{userid}"]
    text = client.getstrings(STRINGS)["stringses"].format(userid, stringses)
    await event.reply(text)
    
@client.Callback(data=r"GetFavCmds:(.*)", onlysubs=False)
async def getfavcmds(event):
    userid = int(event.data_match.group(1).decode("utf-8"))
    data = client.clients[userid].COMMANDS
    topcmds = "\n".join(
        item[1]["command"]
        for item in sorted(data.items(), key=lambda x: x[1]["count"], reverse=True)[:10]
    )
    text = client.getstrings(STRINGS)["favcmds"].format(userid, topcmds)
    await event.reply(text)

def deep_json_parse(data):
    if isinstance(data, dict):
        for key, value in list(data.items()):
            if isinstance(value, str):
                try:
                    parsed_value = json.loads(value)
                    data[key] = deep_json_parse(parsed_value)
                except json.JSONDecodeError:
                    continue
            elif isinstance(value, (dict, list)):
                data[key] = deep_json_parse(value)
    elif isinstance(data, list):
        for i in range(len(data)):
            if isinstance(data[i], str):
                try:
                    parsed_value = json.loads(data[i])
                    data[i] = deep_json_parse(parsed_value)
                except json.JSONDecodeError:
                    continue
            elif isinstance(data[i], (dict, list)):
                data[i] = deep_json_parse(data[i])
    return data_match

@client.Callback(data=r"GetSelfDB:(.*)", onlysubs=False)
async def getselfdb(event):
    userid = int(event.data_match.group(1).decode("utf-8"))
    cluser = client.clients[userid]
    data = cluser.DB.cache
    data = deep_json_parse(data)
    data = json.dumps(data, indent=4, ensure_ascii=False)
    file = cluser.PATH + f"DB-{userid}.json"
    with open(file, "w") as f:
        f.write(str(data))
    text = client.getstrings(STRINGS)["selfdb"].format(userid)
    await event.reply(text, file=file)
    os.remove(file)