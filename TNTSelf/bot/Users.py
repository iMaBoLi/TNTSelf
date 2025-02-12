from TNTSelf import client
from telethon import types, Button
from .Menus import user_menu

STRINGS = {
    "user": "**{STR} Welcome To Users Panel:**\n\n**{STR} UserID:** ( `{}` )",
    "addexpire": "**{STR} User ID:** ( `{}` )\n\n**{STR} Added Expire:** ( `{}` )\n**{STR} Expire:** ( `{}` )",
    "delexpire": "**{STR} User ID:** ( `{}` )\n\n**{STR} Deleted Expire:** ( `{}` )\n**{STR} Expire:** ( `{}` )",
    "useraddexpire": "**{STR} The** ( `{}` ) **Is Added To Your Expires!**\n**{STR} Expire:** ( `{}` )",
    "userdelexpire": "**{STR} The** ( `{}` ) **From Your Expires Deleted!**\n**{STR} Expire:** ( `{}` )",
    "getid": "**{STR} Send UserId To Get Panel For This User:**",
    "getadd": "**{STR} Send Expires Count To Add For User:** ( `{}` )",
    "getdel": "**{STR} Send Expires Count To Delete Of User:** ( `{}` )",
}

@client.BotCommand(pattern="/user", onlyadmins=True)
async def userpanel(event):
    info = await event.client.get_entity(event.sender_id)
    async with client.bot.conversation(event.chat_id) as conv:
        send = await event.respond(client.getstrings(STRINGS)["getid"])
        response = await conv.get_response(send.id)
        userid = int(response.text)
    text = client.getstrings(STRINGS)["user"].format(userid)
    buttons = user_menu(userid)
    await event.reply(text, buttons=buttons)
    
@client.Callback(data="AddCoin\\:(.*)", onlysubs=False)
async def adduexpire(event):
    userid = int(event.data_match.group(1).decode('utf-8'))
    async with client.bot.conversation(event.chat_id) as conv:
        send = await event.respond(client.getstrings(STRINGS)["getadd"].format(userid))
        response = await conv.get_response(send.id)
        count = int(response.text)
    data = client.DB.get_key(userid)
    data["Expires"] += count
    client.DB.set_key(userid, data)
    text = client.getstrings(STRINGS)["addexpire"].format(userid, client.functions.convert_time(count), client.functions.convert_time(data["Expires"]))
    await event.reply(text)
    text = client.getstrings(STRINGS)["useraddexpire"].format(client.functions.convert_time(count), client.functions.convert_time(data["Expires"]))
    await client.bot.send_message(userid, text)
    
@client.Callback(data="DelCoin\\:(.*)", onlysubs=False)
async def deluexpire(event):
    userid = int(event.data_match.group(1).decode('utf-8'))
    async with client.bot.conversation(event.chat_id) as conv:
        send = await event.respond(client.getstrings(STRINGS)["getdel"].format(userid))
        response = await conv.get_response(send.id)
        count = int(response.text)
    data = client.DB.get_key(userid)
    data["Expires"] -= count
    if data["Expires"] < 0:
        data["Expires"] = 0
    client.DB.set_key(userid, data)
    text = client.getstrings(STRINGS)["delexpire"].format(userid, client.functions.convert_time(count), client.functions.convert_time(data["Expires"]))
    await event.reply(text)
    text = client.getstrings(STRINGS)["userdelexpire"].format(client.functions.convert_time(count), client.functions.convert_time(data["Expires"]))
    await client.bot.send_message(userid, text)