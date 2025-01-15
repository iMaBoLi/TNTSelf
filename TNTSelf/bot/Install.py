from TNTSelf import client
from TNTSelf import config
from .Reload import reload_plugins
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
import os
import json

@client.Callback(data="InstallSelf", onlysubs=False)
async def installself(event):
    global client
    edit = await event.respond("`♻️ Please Wait . . .`")
    SELFINFO = client.DB.get_key(event.sender_id)
    if not SELFINFO["Phone"]:
        async with client.bot.conversation(event.chat_id) as conv:
            buttons = [[Button.request_phone(text="Share Phone 📱", resize=True)]]
            send = await event.respond("**• Send Your Number By Click On Button Below:**", buttons=buttons)
            response = await conv.get_response(send.id)
            if not response.media or not isinstance(response.media, types.MessageMediaContact):
                return await send.edit("**• Please Share Your Number With Button Below!**", buttons=None)
            SELFINFO["Phone"] = response.media.phone_number
            client.DB.set_key(event.sender_id, SELFINFO)
            await response.delete()
            await send.delete()
            await event.respond("**• Your Phone Number Was Saved!**", buttons=None)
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
            send = await edit.edit(f"**💎 Ok, Send Your Telegram Code For Your Phone:** ( `{phone}` )\n\n**⚠️ Send Code With Space:** ( __Ex:__ `1 2 3 4 5` )")
            response = await conv.get_response(send.id)
            phone_code = response.text
    except (PhoneNumberInvalidError, TypeError):
        return await edit.edit("**❌ Your Phone Number Is Invalid!**")
    except PhoneNumberFloodError:
        return await edit.edit("**❓ Your Phone Number Is Flooded!**")
    except PhoneNumberBannedError:
        return await edit.edit("**🚫 Your Phone Number Is Banned!**")
    except Exception as error:
        return await edit.edit(f"**🚫 Error!**\n\n`{error}`")
    edit = await event.respond("`♻️ Please Wait . . .`")
    phone_code = phone_code.replace(" ", "")
    try:
        await TLClient.sign_in(phone=phone, code=phone_code, password=None)
        stringsession = TLClient.session.save()
    except (PhoneCodeInvalidError, TypeError):
        return await edit.edit("**❌ Your Telegram Code Is Invalid, Try Again!**")
    except PhoneCodeExpiredError:
        return await edit.edit("**🚫 Your Telegram Code Is Expired, Try Again!**")
    except SessionPasswordNeededError:
        async with client.bot.conversation(event.chat_id) as conv:
            send = await edit.edit(f"**🔐 Ok, Send Your Account 2Fa Password For Your Phone:** ( `{phone}` )")
            response = await conv.get_response(send.id)
            password = response.text
        edit = await event.respond("`♻️ Please Wait . . .`")
        try:
            await TLClient.sign_in(password=password)
            stringsession = TLClient.session.save()
        except PasswordHashInvalidError:
            return await edit.edit("**❌ Your Account Password Is Invalid, Try Again!**")
        except Exception as error:
            return await edit.edit(f"**🚫 Error!**\n\n`{error}`")
    except Exception as error:
        return await edit.edit(f"**🚫 Error!**\n\n`{error}`")
    await edit.delete()
    SESFILE = open(config.SESDIR, "r").read()
    SESSIONS = eval(SESFILE)
    SESNAME = f"User-{event.sender_id}"
    SESSIONS.update({SESNAME: stringsession})
    NEWSESSIONS = json.dumps(SESSIONS, indent=4)
    open(config.SESDIR, "w").write(str(NEWSESSIONS))
    config.SESSIONS = NEWSESSIONS
    edit = await event.respond("**• Setup Self Started!**\n\n`♻️ Please Wait . . .`")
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
        await event.respond("**• Setup Self Completed!**\n\n**• Use From Your Self Now!**")
    else:
        await event.respond("**• Setup Self Is Not Completed!**")
    await edit.delete()
    await client.run_client(_client)