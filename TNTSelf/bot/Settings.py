from TNTSelf.compat import Button
from TNTSelf import client
from .Menus import setting_menu


STRINGS = {
    "settings_title": "⚙️ **TNT Self Settings**\n\nHello, {name}",
    "setregion": "🌐 **Default Time Zone**\n\nCurrent Time Zone: `{region}`",
    "setdregion": "✅ **Time Zone Updated**\n\n🌐 **Region:** `{region}`\n🕒 **Time Zone:** `{timezone}`",
    "denied": "These Settings Belong To Another User.",
}


def _allowed(event, user_id):
    return int(event.sender_id or 0) == int(user_id) or int(event.sender_id or 0) in client.ADMINS


@client.BotCommand(pattern=r"/setting")
async def settingpanel(event):
    user = event.from_user
    greeting = STRINGS["settings_title"].format(name=client.functions.mention(user))
    await event.reply(greeting, buttons=setting_menu(user.id))


@client.Callback(data=r"SetRegion:(\d+)", onlysubs=False)
async def setregion(event):
    user_id = int(event.data_match.group(1))
    if not _allowed(event, user_id):
        return await event.answer(STRINGS["denied"], show_alert=True)
    settings = client.DB.get_key(f"SETTING_{user_id}") or {}
    current = settings.get("DEFAULT_REGION", "---")
    buttons = []
    for name, timezone in client.functions.REGIONS.items():
        label = f"{'✓ ' if timezone == current else ''}{name}"
        buttons.append(Button.inline(label, data=f"SetDRegion:{user_id}:{name}"))
    buttons = client.functions.chunker(buttons, [2, 2])
    buttons.append([Button.inline("↩️ Back", data="BackBotMenu")])
    await event.edit(STRINGS["setregion"].format(region=current), buttons=buttons)


@client.Callback(data=r"SetDRegion:(\d+):(.+)", onlysubs=False)
async def setdefaultregion(event):
    user_id = int(event.data_match.group(1))
    region = event.data_match.group(2)
    if not _allowed(event, user_id):
        return await event.answer(STRINGS["denied"], show_alert=True)
    timezone = client.functions.REGIONS.get(region)
    if not timezone:
        return await event.answer("Invalid Time Zone.", show_alert=True)
    settings = client.DB.get_key(f"SETTING_{user_id}") or {}
    settings["DEFAULT_REGION"] = timezone
    client.DB.set_key(f"SETTING_{user_id}", settings)
    await event.edit(
        STRINGS["setdregion"].format(region=region, timezone=timezone),
        buttons=setting_menu(user_id),
    )
