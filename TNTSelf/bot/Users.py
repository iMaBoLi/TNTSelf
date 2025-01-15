from TNTSelf import client
from telethon import types, Button
from .Menus import user_menu

STRINGS = {
    "user": "**{STR} User Panel:** ( `{}` )",
}

@client.BotCommand(pattern="/user", onlyadmins=True)
async def startbot(event):
    info = await event.client.get_entity(event.sender_id)
    async with client.bot.conversation(event.chat_id) as conv:
        send = await event.respond("**• Send UserID To Get Panel:**")
        response = await conv.get_response(send.id)
        userid = int(response.text)
    text = client.getstrings(STRINGS)["user"].format(userid)
    buttons = user_menu(userid)
    await event.reply(text, buttons=buttons)