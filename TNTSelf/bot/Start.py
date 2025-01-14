from TNTSelf import client
from telethon import types, Button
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
            "Phone": 0,
        }
        client.DB.set_key(info.id, SELFINFO)
    if not SELFINFO["Phone"]:
        async with client.bot.conversation(event.chat_id) as conv:
            buttons = [[Button.request_phone(text="Share Phone 📱", resize=True)]]
            send = await event.respond("**• Send Your Number By Click On Button Below:**", buttons=buttons)
            response = await conv.get_response(send.id)
            if not response.media or not isinstance(response.media, types.MessageMediaContact):
                return await send.edit("**• Please Share Your Number With Button Below!**", buttons=None)
            SELFINFO["Phone"] = response.media.phone_number
            client.DB.set_key(info.id, SELFINFO)
            await response.delete()
            await send.delete()
            await event.respond("**• Your Phone Number Was Saved!**", buttons=None)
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
