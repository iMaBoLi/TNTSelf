from TNTSelf import client
from .Menus import main_menu

STRINGS = {
    "start": "**{STR} Hello {}**\n\n**{STR} Welcome To TNT Self Manager Bot!**\n\n**{STR} This Robot Was Created For Convenient Buying And Managing Your TNT-Self!**",
}

@client.BotCommand(pattern="/start")
async def startbot(event):
    info = await event.client.get_entity(event.sender_id)
    mention = client.functions.mention(info)
    text = client.getstrings(STRINGS)["start"].format(mention)
    buttons = main_menu(info.id)
    await event.reply(text, buttons=buttons)

@client.Callback(data="BackBotMenu", onlysubs=False)
async def backmenubot(event):
    info = await event.client.get_entity(event.sender_id)
    mention = client.functions.mention(info)
    text = client.getstrings(STRINGS)["start"].format(mention)
    buttons = main_menu(info.id)
    await event.edit(text, buttons=buttons)
