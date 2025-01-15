from TNTSelf import client
from TNTSelf import config
from .Reload import reload_plugins
from .Menus import main_menu
from telethon.sync import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import (
    PhoneNumberInvalidError,
    PhoneNumberFloodError,
    PhoneNumberBannedError,
    PhoneCodeInvalidError,
    PhoneCodeExpiredError,
    SessionPasswordNeededError,
    PasswordHashInvalidError,
)
from traceback import format_exc
import os
import json

STRINGS = {
    "shareph": "**⚠️ You Must Save Your Phone Number In The Bot!**\n\n**{STR} Please Share Your Phone Number Using The Option Below!**",
    "notshare": "**⚠️ Please Share Your Phone Number Using The Option Below!**\n\n**{STR} Start Again Bot: /start**",
    "savenum": "**✅ Your Phone Number Was Saved!**\n\n**{STR} Phone Number:** ( `{}` )",
    "sendcode": "**{STR} Please Enter The 5-digit Code Received From Telegram:** ( `{}` )\n\n**⚠️ Send Code With Space:**\n__Ex:__ ( `1 2 3 4 5` )",
    "sendpass": "**⚠️ Your Account 2-Fa Password Is Enabel!**\n\n**{STR} Please Enter The 2-Fa Password For Your Account:** ( `{}` )",
    "error": "**🚫 Error 🚫**\n\n**{STR}** `{}`",
    "pherror": "**🚫 Error 🚫**\n\n**{STR} Sorry, Your Phone Number** ( `{}` ) **Is {}!**",
    "codeerror": "**🚫 Error 🚫**\n\n**{STR} Sorry, Your Entered Phone Number Code** ( `{}` ) **Is {}!**",
    "paserror": "**🚫 Error 🚫**\n\n**{STR} Sorry, Your Entered Phone Number Password** ( `{}` ) **Is Invalid!**",
    "setuping": "**{STR} Setup Self Started Now!**\n\n`{STR} Please Wait . . .`",
    "setuped": "**🎉 Setup Self Is Completed Now!**\n\n**{STR} You Can Use From Your Self Now!**",
    "notsetup": "**🚫 Setup Self Is Not Completed!**\n\n**{STR} Please Try Again!**",
}

@client.Callback(data="InstallSelf", onlysubs=False)
async def installself(event):
    global client
    edit = await event.respond(client.STRINGS["wait"])
    SELFINFO = client.DB.get_key(event.sender_id)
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
    phone = SELFINFO["Phone"]
    TLClient = TelegramClient(
        session=StringSession(),
        api_id=config.APIID,
        api_hash=config.APIHASH,
    )
    await TLClient.connect()
    try:
        scode = await TLClient.send_code_request(phone, force_sms=False)
        async with client.bot.conversation(event.chat_id) as conv:
            text = client.getstrings(STRINGS)["sendcode"].format(phone)
            send = await edit.edit(text)
            response = await conv.get_response(send.id)
            phone_code = response.text
    except (PhoneNumberInvalidError, TypeError):
        return await edit.edit(client.getstrings(STRINGS)["pherror"].format(phone, "Invalid"))
    except PhoneNumberFloodError:
        return await edit.edit(client.getstrings(STRINGS)["pherror"].format(phone, "Flooded"))
    except PhoneNumberBannedError:
        return await edit.edit(client.getstrings(STRINGS)["pherror"].format(phone, "Banned"))
    except:
        return await edit.edit(client.getstrings(STRINGS)["error"].format(format_exc()))
    edit = await event.respond(client.STRINGS["wait"])
    phone_code = phone_code.replace(" ", "")
    try:
        await TLClient.sign_in(phone=phone, code=phone_code, password=None)
        stringsession = TLClient.session.save()
    except (PhoneCodeInvalidError, TypeError):
        return await edit.edit(client.getstrings(STRINGS)["codeerror"].format(phone_code, "Invalid"))
    except PhoneCodeExpiredError:
        return await edit.edit(client.getstrings(STRINGS)["codeerror"].format(phone_code, "Expired"))
    except SessionPasswordNeededError:
        async with client.bot.conversation(event.chat_id) as conv:
            send = await edit.edit(client.getstrings(STRINGS)["sendpass"].format(phone))
            response = await conv.get_response(send.id)
            password = response.text
        edit = await event.respond(client.STRINGS["wait"])
        try:
            await TLClient.sign_in(password=password)
            stringsession = TLClient.session.save()
        except PasswordHashInvalidError:
            return await edit.edit(client.getstrings(STRINGS)["paserror"].format(password))
        except:
            return await edit.edit(client.getstrings(STRINGS)["error"].format(format_exc()))
    except:
        return await edit.edit(client.getstrings(STRINGS)["error"].format(format_exc()))
    await edit.delete()
    SESFILE = open(config.SESDIR, "r").read()
    SESSIONS = eval(SESFILE)
    SESNAME = f"User-{event.sender_id}"
    SESSIONS.update({SESNAME: stringsession})
    NEWSESSIONS = json.dumps(SESSIONS, indent=4)
    open(config.SESDIR, "w").write(str(NEWSESSIONS))
    config.SESSIONS = NEWSESSIONS
    edit = await event.respond(client.getstrings(STRINGS)["setuping"])
    _client = await client.create_client(SESNAME, stringsession)
    await _client.connect()
    client.add_client_vars(_client)
    try:
        await reload_plugins()
    except:
        pass
    await client.setup_selfs()
    if event.sender_id in client.clients:
        data = client.DB.get_key(event.sender_id)
        data["Runned"] = True
        client.DB.set_key(event.sender_id, data)
        buttons = main_menu(event.sender_id)
        await event.respond(client.getstrings(STRINGS)["setuped"], buttons=buttons)
    else:
        buttons = main_menu(event.sender_id)
        await event.respond(client.getstrings(STRINGS)["notsetup"], buttons=buttons)
    await edit.delete()