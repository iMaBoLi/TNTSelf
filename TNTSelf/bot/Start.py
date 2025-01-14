from TNTSelf import client
from .Menus import main_menu

STRINGS = {
    "start": "**{STR} Hello {}**\n\n**{STR} Welcome To TNT Self Manager Bot!**",
}

@client.BotCommand(pattern="/start")
async def startbot(event):
    info = await event.client.get_entity(event.sender_id)
    mention = client.functions.mention(info)
    text = client.getstrings(STRINGS)["start"].format(mention)
    buttons = main_menu(info.id)
    await event.reply(text, buttons=buttons)
