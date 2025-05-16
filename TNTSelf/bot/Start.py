from TNTSelf import client
from telethon import types, Button
from .Menus import main_menu

STRINGS = {
    "start": "**{STR} Hello {}** ( `{}` )\n\n**{STR} Welcome To TNT Self Manager Bot!**\n\n**{STR} This Robot Was Created For Convenient Buying And Managing Your TNT-Self!**",
    "userid": "**{STR} Your ID:** ( `{}` )",
    "shareph": "**⚠️ You Must Save Your Phone Number In The Bot!**\n\n**{STR} Please Share Your Phone Number Using The Option Below!**",
    "notshare": "**⚠️ Please Share Your Phone Number Using The Option Below!**\n\n**{STR} Start Again Bot: /start**",
    "savenum": "**✅ Your Phone Number Was Saved!**\n\n**{STR} Phone Number:** ( `{}` )"
}

@client.BotCommand(pattern="/start")
async def startbot(event):
    info = await event.client.get_entity(event.sender_id)
    SELFINFO = client.DB.get_key(info.id)
    if not SELFINFO["Phone"]:
        async with client.bot.conversation(event.chat_id) as conv:
            buttons = [[Button.request_phone(text="Share Phone 📱", resize=True)]]
            text = client.getstrings(STRINGS)["shareph"]
            send = await event.respond(text, buttons=buttons)
            response = await conv.get_response(send.id)
            if not response.media or not isinstance(response.media, types.MessageMediaContact):
                text = client.getstrings(STRINGS)["notshare"]
                return await send.edit(text, buttons=None)
            phnumber = "+" + str(response.media.phone_number)
            SELFINFO["Phone"] = phnumber
            client.DB.set_key(info.id, SELFINFO)
            await response.delete()
            await send.delete()
            text = client.getstrings(STRINGS)["savenum"].format(phnumber)
            await event.respond(text, buttons=None)
    mention = client.functions.mention(info)
    text = client.getstrings(STRINGS)["start"].format(mention, info.id)
    buttons = main_menu(info.id)
    await event.reply(text, buttons=buttons)

@client.BotCommand(pattern="/id")
async def getuserid(event):
    text = client.getstrings(STRINGS)["userid"].format(event.sender_id)
    await event.reply(text)
    
@client.Callback(data="BackBotMenu", onlysubs=False)
async def backmenubot(event):
    info = await event.client.get_entity(event.sender_id)
    mention = client.functions.mention(info)
    text = client.getstrings(STRINGS)["start"].format(mention, info.id)
    buttons = main_menu(info.id)
    await event.edit(text, buttons=buttons)
