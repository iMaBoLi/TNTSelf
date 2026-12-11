import time

from telethon import Button, events, types
from TNTSelf import client
from .Menus import main_menu
from .common import user_data


STRINGS = {
    "start": "👋 **Hello, {name}!**\\n\\nWelcome to **TNT Self**.\\n\\n🆔 ID: `{user_id}`",
    "userid": "🆔 Your ID: `{user_id}`",
    "phone_title": "🔐 **One quick step before you begin**",
    "phone_text": "To unlock the manager, share your own Telegram phone number using the button below.\\n\\n🔒 Your number is stored in the bot database. Typed phone numbers are not accepted.",
    "share": "📱 Share my phone number",
    "phone_only": "⚠️ Please use the **Share my phone number** button. Typed phone numbers are not accepted.",
    "phone_wrong": "❌ Please share your own contact using the button below.",
    "phone_saved": "✅ **Phone number verified and saved.**\\n\\nAll manager features are now available.",
}


def _phone_keyboard():
    return [[Button.request_phone(
        client.getstrings(STRINGS)["share"],
        resize=True,
        single_use=True,
    )]]


def _welcome(user):
    return client.getstrings(STRINGS)["start"].format(
        name=client.functions.mention(user),
        user_id=user.id,
    )


@client.BotCommand(pattern=r"/start(?:\\s+.*)?")
async def startbot(event):
    user = await event.get_sender()
    data = user_data(user.id)
    if not (data.get("PhoneVerified") and data.get("Phone")):
        return await event.respond(
            client.getstrings(STRINGS)["phone_title"] + "\\n\\n" +
            client.getstrings(STRINGS)["phone_text"],
            buttons=_phone_keyboard(),
        )
    await event.respond(_welcome(user), buttons=main_menu(user.id))


async def _verify_shared_contact(event):
    if not event.is_private or event.out or not event.sender_id:
        return
    user_id = int(event.sender_id)
    data = user_data(user_id)
    if data.get("PhoneVerified") and data.get("Phone"):
        return

    media = getattr(event.message, "media", None)
    if not isinstance(media, types.MessageMediaContact):
        raw = (event.raw_text or "").strip()
        if raw and not raw.startswith("/"):
            await event.reply(
                client.getstrings(STRINGS)["phone_only"],
                buttons=_phone_keyboard(),
            )
        return

    contact = media
    if contact.user_id != user_id:
        await event.reply(
            client.getstrings(STRINGS)["phone_wrong"],
            buttons=_phone_keyboard(),
        )
        return

    phone = str(contact.phone_number or "").strip()
    digits = phone.lstrip("+")
    if not digits.isdecimal() or not 7 <= len(digits) <= 15:
        await event.reply(
            client.getstrings(STRINGS)["phone_wrong"],
            buttons=_phone_keyboard(),
        )
        return

    data["Phone"] = phone if phone.startswith("+") else "+" + phone
    data["PhoneVerified"] = True
    data["PhoneVerifiedAt"] = int(time.time())
    client.DB.set_key(user_id, data)

    try:
        await event.delete()
    except Exception:
        pass

    user = await event.get_sender()
    await client.bot.send_message(
        user_id,
        client.getstrings(STRINGS)["phone_saved"],
        buttons=Button.clear(),
    )
    await client.bot.send_message(
        user_id,
        _welcome(user),
        buttons=main_menu(user_id),
    )


client.bot.add_event_handler(
    _verify_shared_contact,
    events.NewMessage(incoming=True),
)


@client.BotCommand(pattern=r"/id")
async def getuserid(event):
    await event.reply(client.getstrings(STRINGS)["userid"].format(user_id=event.sender_id))


@client.Callback(data="BackBotMenu", onlysubs=False)
async def backmenubot(event):
    user = await event.get_sender()
    await event.edit(_welcome(user), buttons=main_menu(user.id))
