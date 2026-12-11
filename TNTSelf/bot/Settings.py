from telethon import Button
from TNTSelf import client
from TNTSelf.functions.i18n import LANGUAGES, get_language, text
from .Menus import setting_menu


STRINGS = {
    "setregion": {
        "en": "🌐 **Default Time Zone**\n\nCurrent time zone: `{region}`",
        "fa": "🌐 **منطقه زمانی پیش‌فرض**\n\nمنطقه زمانی فعلی: `{region}`",
    },
    "setdregion": {
        "en": "✅ **Time Zone Updated**\n\n🌐 **Region:** `{region}`\n🕒 **Time Zone:** `{timezone}`",
        "fa": "✅ **منطقه زمانی به‌روزرسانی شد**\n\n🌐 **منطقه:** `{region}`\n🕒 **منطقه زمانی:** `{timezone}`",
    },
}


def _allowed(event, user_id):
    return int(event.sender_id or 0) == int(user_id) or int(event.sender_id or 0) in client.ADMINS


def _lang(event, user_id):
    return get_language("bot", user_id=user_id, global_db=client.DB)


def _translated(key, language, **values):
    item = STRINGS[key]
    return item.get(language, item["en"]).format(**values)


@client.BotCommand(pattern=r"/setting")
async def settingpanel(event):
    user = await event.get_sender()
    language = _lang(event, user.id)
    greeting = text("settings_title", language, name=client.functions.mention(user))
    await event.reply(greeting, buttons=setting_menu(user.id, language))


@client.Callback(data=r"SetLanguage:(bot|self):(\d+)", onlysubs=False)
async def set_language_menu(event):
    scope = event.data_match.group(1).decode("utf-8")
    user_id = int(event.data_match.group(2).decode("utf-8"))
    if not _allowed(event, user_id):
        return await event.answer("These settings belong to another user.", alert=True)
    language = _lang(event, user_id)
    target = text("language_bot" if scope == "bot" else "language_self", language)
    buttons = [
        [Button.inline(label, data=f"SetLanguageValue:{scope}:{user_id}:{code}")]
        for code, label in LANGUAGES.items()
    ]
    buttons.append([Button.inline(text("back", language), data="BackBotMenu")])
    await event.edit(
        text("language_choose", language, target=target),
        buttons=buttons,
    )


@client.Callback(data=r"SetLanguageValue:(bot|self):(\d+):(en|fa)", onlysubs=False)
async def save_language(event):
    scope = event.data_match.group(1).decode("utf-8")
    user_id = int(event.data_match.group(2).decode("utf-8"))
    language = event.data_match.group(3).decode("utf-8")
    if not _allowed(event, user_id):
        return await event.answer("These settings belong to another user.", alert=True)
    if scope == "bot":
        client.DB.set_key(f"LANGUAGE_BOT_{user_id}", language)
    else:
        account = client.clients.get(user_id)
        if not account:
            current = _lang(event, user_id)
            return await event.answer(text("language_not_installed", current), alert=True)
        account.DB.set_key("LANGUAGE", language)
    await event.answer(text("language_saved", language), alert=True)
    user = await event.get_sender()
    await event.edit(
        text("settings_title", language if scope == "bot" else _lang(event, user_id),
             name=client.functions.mention(user)),
        buttons=setting_menu(user_id, language if scope == "bot" else _lang(event, user_id)),
    )


@client.Callback(data=r"SetRegion:(\d+)", onlysubs=False)
async def setregion(event):
    user_id = int(event.data_match.group(1).decode("utf-8"))
    if not _allowed(event, user_id):
        return await event.answer("These settings belong to another user.", alert=True)
    language = _lang(event, user_id)
    settings = client.DB.get_key(f"SETTING_{user_id}") or {}
    current = settings.get("DEFAULT_REGION", "---")
    buttons = []
    for name, timezone in client.functions.REGIONS.items():
        label = f"{'✓ ' if timezone == current else ''}{name}"
        buttons.append(Button.inline(label, data=f"SetDRegion:{user_id}:{name}"))
    buttons = client.functions.chunker(buttons, [2, 2])
    buttons.append([Button.inline(text("back", language), data="BackBotMenu")])
    await event.edit(_translated("setregion", language, region=current), buttons=buttons)


@client.Callback(data=r"SetDRegion:(\d+):(.+)", onlysubs=False)
async def setdefaultregion(event):
    user_id = int(event.data_match.group(1).decode("utf-8"))
    region = event.data_match.group(2).decode("utf-8")
    if not _allowed(event, user_id):
        return await event.answer("These settings belong to another user.", alert=True)
    language = _lang(event, user_id)
    timezone = client.functions.REGIONS.get(region)
    if not timezone:
        return await event.answer("Invalid time zone.", alert=True)
    settings = client.DB.get_key(f"SETTING_{user_id}") or {}
    settings["DEFAULT_REGION"] = timezone
    client.DB.set_key(f"SETTING_{user_id}", settings)
    await event.edit(
        _translated("setdregion", language, region=region, timezone=timezone),
        buttons=setting_menu(user_id, language),
    )
