from TNTSelf import client
from .Menus import main_menu

STRINGS = {
    "start": "**{STR} Hello {}**\n\n**{STR} Welcome To TNT Self Manager Bot!**\n\n**{STR} This Robot Was Created For Convenient Buying And Managing Your TNT-Self!**",
}

@client.BotCommand(pattern="/start")
async def startbot(event):
    info = await event.client.get_entity(event.sender_id)
    SELFINFO = client.DB.get_key(info.id)
    if not SELFINFO:
        SELFINFO = {
            "Expire": 0,
            "Coins": 0,
            "Invites": 0,
            "Runned": False,
        }
        self.DB.set_key(info.id, SELFINFO)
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
