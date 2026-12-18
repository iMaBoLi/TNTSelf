import time

from pyrogram import filters
from pyrogram.handlers import MessageHandler

from TNTSelf import client, conversation
from TNTSelf.compat import Button, markup
from .Menus import main_menu
from .common import user_data, bot_settings, is_admin, audit


STRINGS = {
    "start": "👋 **Hello, {name}!**\n\nWelcome to **TNT Self**.\n\n🆔 ID: `{user_id}`",
    "userid": "🆔 Your ID: `{user_id}`",
    "phone_title": "🔐 **One quick step before you begin**",
    "phone_text": "To unlock the manager, share your own Telegram phone number using the button below.\n\n🔒 Your number is stored in the bot database. Typed phone numbers are not accepted.",
    "share": "📱 Share my phone number",
    "phone_only": "⚠️ Please use the **Share my phone number** button. Typed phone numbers are not accepted.",
    "phone_wrong": "❌ Please share your own contact using the button below.",
    "phone_saved": "✅ **Phone number verified and saved.**\n\nAll manager features are now available.",
}


def _phone_keyboard(user_id=None):
    return [[Button.request_phone(STRINGS["share"])]]


def _welcome(user):
    text = STRINGS["start"].format(
        name=client.functions.mention(user),
        user_id=user.id,
    )
    extra = bot_settings().get("welcome_extra")
    return text + (f"\n\n{extra}" if extra else "")


@client.BotCommand(pattern=r"/start(?:\s+.*)?")
async def startbot(event):
    user = await event.get_sender()
    data = user_data(user.id)
    if not (data.get("PhoneVerified") and data.get("Phone")):
        if not bot_settings()["registration"] and not is_admin(user.id):
            return await event.respond("🔒 Registration is currently closed. Please try again later.")
        return await event.respond(
            STRINGS["phone_title"] + "\n\n" +
            STRINGS["phone_text"],
            buttons=_phone_keyboard(user.id),
        )
    await event.respond(_welcome(user), buttons=main_menu(user.id))


async def _verify_shared_contact(app, event):
    if conversation.waiting(event.chat_id, event.sender_id):
        return
    if not event.is_private or event.out or not event.sender_id:
        return
    user_id = int(event.sender_id)
    data = user_data(user_id)
    if data.get("PhoneVerified") and data.get("Phone"):
        return

    contact = event.contact
    if contact is None:
        raw = (event.raw_text or "").strip()
        if raw and not raw.startswith("/"):
            await event.reply(
                STRINGS["phone_only"],
                buttons=_phone_keyboard(user_id),
            )
        return

    if contact.user_id != user_id:
        await event.reply(
            STRINGS["phone_wrong"],
            buttons=_phone_keyboard(user_id),
        )
        return

    phone = str(contact.phone_number or "").strip()
    digits = phone.lstrip("+")
    if not digits.isdecimal() or not 7 <= len(digits) <= 15:
        await event.reply(
            STRINGS["phone_wrong"],
            buttons=_phone_keyboard(),
        )
        return

    data["Phone"] = phone if phone.startswith("+") else "+" + phone
    if not bot_settings()["registration"] and not is_admin(user_id):
        await event.reply("🔒 Registration is currently closed. Please try again later.")
        return

    data["PhoneVerified"] = True
    data["PhoneVerifiedAt"] = int(time.time())
    trial = int(bot_settings().get("trial_minutes") or 0)
    if trial > 0 and not data.get("TrialGiven"):
        data["Expires"] = max(0, int(data.get("Expires", 0))) + trial
        data["TrialGiven"] = True
    client.DB.set_key(user_id, data)

    try:
        await event.delete()
    except Exception:
        pass

    user = await event.get_sender()
    await client.bot.send_message(
        user_id,
        STRINGS["phone_saved"],
        reply_markup=Button.clear(),
    )
    await client.bot.send_message(
        user_id,
        _welcome(user),
        reply_markup=markup(main_menu(user_id)),
    )


client.add_bot_handler(
    MessageHandler(_verify_shared_contact, filters.private & filters.incoming & ~filters.regex(r"^/"))
)


@client.BotCommand(pattern=r"/id")
async def getuserid(event):
    await event.reply(client.getstrings(STRINGS)["userid"].format(user_id=event.sender_id))


@client.Callback(data="BackBotMenu", onlysubs=False)
async def backmenubot(event):
    user = await event.get_sender()
    await event.edit(_welcome(user), buttons=main_menu(user.id))
