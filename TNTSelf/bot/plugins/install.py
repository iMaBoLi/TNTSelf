from TNTSelf.bot import BOT
from TNTSelf.bot.events import Command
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

@Command(pattern="/create")
async def createsession(event):
    async with BOT.conversation(event.chat_id) as conv:
        send = await event.respond("**📱 Ok, Send Your API ID:**")
        response = await conv.get_response(send.id)
        API_ID = int(response.text)
    async with BOT.conversation(event.chat_id) as conv:
        send = await event.respond("**📱 Ok, Send Your API HASH:**")
        response = await conv.get_response(send.id)
        API_HASH = str(response.text)
    async with BOT.conversation(event.chat_id) as conv:
        send = await event.respond("**📱 Ok, Send Your Phone Number:**\n\n__• Ex: +19307777777 __")
        response = await conv.get_response(send.id)
        phone = response.text
    edit = await event.respond("`♻️ Please Wait . . .`")
    client = TelegramClient(
        session=StringSession(),
        api_id=API_ID,
        api_hash=API_HASH,
    )
    await client.connect()
    try:
        scode = await client.send_code_request(phone, force_sms=False)
        async with BOT.conversation(event.chat_id) as conv:
            send = await edit.edit(f"**💎 Ok, Send Your Telegram Code For Your Phone:** ( `{phone}` )")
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
        await client.sign_in(phone=phone, code=phone_code, password=None)
        stringsession = client.session.save()
    except (PhoneCodeInvalidError, TypeError):
        return await edit.edit("**❌ Your Telegram Code Is Invalid, Try Again!**")
    except PhoneCodeExpiredError:
        return await edit.edit("**🚫 Your Telegram Code Is Expired, Try Again!**")
    except SessionPasswordNeededError:
        async with BOT.conversation(event.chat_id) as conv:
            send = await edit.edit(f"**🔐 Ok, Send Your Account 2Fa Password For Your Phone:** ( `{phone}` )")
            response = await conv.get_response(send.id)
            password = response.text
        edit = await event.respond("`♻️ Please Wait . . .`")
        try:
            await client.sign_in(password=password)
            stringsession = client.session.save()
        except PasswordHashInvalidError:
            return await edit.edit("**❌ Your Account Password Is Invalid, Try Again!**")
        except Exception as error:
            return await edit.edit(f"**🚫 Error!**\n\n`{error}`")
    except Exception as error:
        return await edit.edit(f"**🚫 Error!**\n\n`{error}`")
    info = {
        "api_id": API_ID,
        "api_hash": API_HASH,
        "session": stringsession,
        "botsession": "SESSION",
    }
    info = json.dumps(info, indent=4)
    await event.reply(str(info))

@Command(pattern="/botcreate")
async def createsessionbot(event):
    async with BOT.conversation(event.chat_id) as conv:
        send = await event.respond("**📱 Ok, Send Your Bot Token:**\n\n")
        response = await conv.get_response(send.id)
        bottoken = response.text
    sname = str(even.sender_id) + ".session"
    try:
        client = TelegramClient(
            session=sname,
            api_id=22881256,
            api_hash="11c05c7c8eec71bb2c940571dca3cc95",
        ).start(bot_token=bottoken)
        await client.connect()
        botsession = client.session.save()
    except Exception as error:
        return await event.reply(f"**🚫 Error!**\n\n`{error}`")
    info = {
        "botsession": botsession,
    }
    info = json.dumps(info, indent=4)
    await event.reply(str(info))
    os.remove(sname)