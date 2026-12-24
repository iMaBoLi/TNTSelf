import time

from pyrogram import filters
from pyrogram.handlers import MessageHandler

from TNTSelf import client, conversation
from TNTSelf.compat import Button, markup
from .Menus import main_menu
from .common import user_data, bot_settings, is_admin, audit
from .Shop import set_referrer


STRINGS = {
    "start": "**֍ Hello, {name}!**\n\nWelcome To **TNT Self**.\n\n**֍ ID:** `{user_id}`",
    "userid": "**֍ Your ID: `{user_id}`**",
    "phone_title": "**֍ One Quick Step Before You Begin**",
    "phone_text": "**֍ To Unlock The Manager, Share Your Own Telegram Phone Number Using The Button Below.**\n\n🔒 Your Number Is Stored In The Bot Database. Typed Phone Numbers Are Not Accepted.",
    "share": "📱 Share My Phone Number",
    "phone_only": "**֍ Please Use The Share My Phone Number Button.** Typed Phone Numbers Are Not Accepted.",
    "phone_wrong": "**֍ Please Share Your Own Contact Using The Button Below.**",
    "phone_saved": "**֍ Phone Number Verified And Saved.**\n\nAll Manager Features Are Now Available.",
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
    set_referrer(user.id, event.text)
    data = user_data(user.id)
    if not (data.get("PhoneVerified") and data.get("Phone")):
        if not bot_settings()["registration"] and not is_admin(user.id):
            return await event.respond("**֍ Registration Is Currently Closed. Please Try Again Later.**")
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
        await event.reply("**֍ Registration Is Currently Closed. Please Try Again Later.**")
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
