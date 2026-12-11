import asyncio

from telethon import Button, types
from TNTSelf import client
from .Menus import main_menu
from .common import user_data


STRINGS = {
    "start": "👋 **Hello, {name}!**\\n\\nWelcome to **TNT Self**.\\n\\n🆔 ID: `{user_id}`",
    "userid": "🆔 Your ID: `{user_id}`",
    "phone_title": "🔐 **One quick step before you begin**",
    "phone_text": "To unlock the manager, share your own Telegram phone number using the button below.\\n\\n🔒 Your number is stored securely in the bot database and is never accepted as typed text.",
    "share": "📱 Share my phone number",
    "phone_only": "⚠️ Please use the **Share my phone number** button. Typed phone numbers are not accepted.",
    "phone_wrong": "❌ Please share your own contact using the button below.",
    "phone_saved": "✅ **Phone number verified and saved.**\\n\\nAll manager features are now available.",
}


@client.BotCommand(pattern=r"/start(?:\\s+.*)?")
async def startbot(event):
    user = await event.get_sender()
    data = user_data(user.id)

    if not (data.get("PhoneVerified") and data.get("Phone")):
        try:
            async with client.bot.conversation(event.chat_id, timeout=300, exclusive=True) as conv:
                prompt = await conv.send_message(
                    client.getstrings(STRINGS)["phone_title"] + "\\n\\n" +
                    client.getstrings(STRINGS)["phone_text"],
                    buttons=[[Button.request_phone(client.getstrings(STRINGS)["share"], resize=True, single_use=True)]],
                )
                while True:
                    response = await conv.get_response()
                    media = getattr(response, "media", None)
                    if not isinstance(media, types.MessageMediaContact):
                        try:
                            await response.delete()
                        except Exception:
                            pass
                        await conv.send_message(
                            client.getstrings(STRINGS)["phone_only"],
                            buttons=[[Button.request_phone(client.getstrings(STRINGS)["share"], resize=True, single_use=True)]],
                        )
                        continue

                    contact = media
                    if response.sender_id != user.id or contact.user_id != user.id:
                        try:
                            await response.delete()
                        except Exception:
                            pass
                        await conv.send_message(
                            client.getstrings(STRINGS)["phone_wrong"],
                            buttons=[[Button.request_phone(client.getstrings(STRINGS)["share"], resize=True, single_use=True)]],
                        )
                        continue

                    phone = str(contact.phone_number or "").strip()
                    digits = phone.lstrip("+")
                    if not digits.isdecimal() or not 7 <= len(digits) <= 15:
                        await conv.send_message(
                            client.getstrings(STRINGS)["phone_wrong"],
                            buttons=[[Button.request_phone(client.getstrings(STRINGS)["share"], resize=True, single_use=True)]],
                        )
                        continue

                    data["Phone"] = phone if phone.startswith("+") else "+" + phone
                    data["PhoneVerified"] = True
                    data["PhoneVerifiedAt"] = int(__import__("time").time())
                    client.DB.set_key(user.id, data)
                    try:
                        await response.delete()
                    except Exception:
                        pass
                    await conv.send_message(client.getstrings(STRINGS)["phone_saved"], buttons=Button.clear())
                    break
        except asyncio.TimeoutError:
            return await event.respond(
                client.getstrings(STRINGS)["phone_text"],
                buttons=[[Button.request_phone(client.getstrings(STRINGS)["share"], resize=True, single_use=True)]],
            )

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
