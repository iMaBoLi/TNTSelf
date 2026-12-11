from telethon import Button, types
from TNTSelf import client
from .Menus import main_menu
from .common import user_data

STRINGS = {
    "start": "👋 **Hello, {name}!**\n\nWelcome to the **TNT Self** manager bot.\n\n🆔 ID: `{user_id}`",
    "userid": "🆔 Your ID: `{user_id}`",
}


@client.BotCommand(pattern=r"/start(?:\s+.*)?")
async def startbot(event):
    user = await event.get_sender()
    user_data(user.id)
    text = client.getstrings(STRINGS)["start"].format(
        name=client.functions.mention(user), user_id=user.id
    )
    await event.respond(text, buttons=main_menu(user.id))


@client.BotCommand(pattern=r"/id")
async def getuserid(event):
    await event.reply(client.getstrings(STRINGS)["userid"].format(user_id=event.sender_id))


@client.Callback(data="BackBotMenu", onlysubs=False)
async def backmenubot(event):
    user = await event.get_sender()
    text = client.getstrings(STRINGS)["start"].format(
        name=client.functions.mention(user), user_id=user.id
    )
    await event.edit(text, buttons=main_menu(user.id))
