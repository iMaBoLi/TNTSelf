from TNTSelf import client
from telethon import types, Button
from .Menus import user_menu

STRINGS = {
    "user": "**{STR} Welcome To Users Panel:**\n\n**{STR} UserID:** ( `{}` )",
    "addcoin": "**{STR} User ID:** ( `{}` )\n\n**{STR} Added Coins:** ( `{}` )\n**{STR} All Coins:** ( `{}` )",
    "delcoin": "**{STR} User ID:** ( `{}` )\n\n**{STR} Deleted Coins:** ( `{}` )\n**{STR} All Coins:** ( `{}` )",
    "useraddcoin": "**{STR} The** ( `{}` ) **Coin Is Added To Your Coins!**\n**{STR} All Coins:** ( `{}` )",
    "userdelcoin": "**{STR} The** ( `{}` ) **Coin From Your Coins Deleted!**\n**{STR} All Coins:** ( `{}` )",
    "getid": "**{STR} Send UserId To Get Panel For This User:**",
    "getadd": "**{STR} Send Coins Count To Add For User:** ( `{}` )",
    "getdel": "**{STR} Send Coins Count To Delete Of User:** ( `{}` )",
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
async def adducoin(event):
    userid = int(event.data_match.group(1).decode('utf-8'))
    async with client.bot.conversation(event.chat_id) as conv:
        send = await event.respond(client.getstrings(STRINGS)["getadd"].format(userid))
        response = await conv.get_response(send.id)
        count = int(response.text)
    data = client.DB.get_key(userid)
    data["Coins"] += count
    client.DB.set_key(userid, data)
    text = client.getstrings(STRINGS)["addcoin"].format(userid, count, data["Coins"])
    await event.reply(text)
    text = client.getstrings(STRINGS)["useraddcoin"].format(count, data["Coins"])
    await client.bot.send_message(userid, text)
    
@client.Callback(data="DelCoin\\:(.*)", onlysubs=False)
async def delucoin(event):
    userid = int(event.data_match.group(1).decode('utf-8'))
    async with client.bot.conversation(event.chat_id) as conv:
        send = await event.respond(client.getstrings(STRINGS)["getdel"].format(userid))
        response = await conv.get_response(send.id)
        count = int(response.text)
    data = client.DB.get_key(userid)
    data["Coins"] -= count
    if data["Coins"] < 0:
        data["Coins"] = 0
    client.DB.set_key(userid, data)
    text = client.getstrings(STRINGS)["delcoin"].format(userid, count, data["Coins"])
    await event.reply(text)
    text = client.getstrings(STRINGS)["userdelcoin"].format(count, data["Coins"])
    await client.bot.send_message(userid, text)