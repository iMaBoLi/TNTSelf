from telethon import Button
from TNTSelf import client
from .Menus import setting_menu


STRINGS = {
    "setting": "⚙️ **TNT Self Settings**\n\nHello, {name}",
    "setregion": "🌐 **Default Time Zone**\n\nCurrent time zone: `{region}`",
    "setdregion": "✅ **Time Zone Updated**\\n\\n🌐 **Region:** `{region}`\\n🕒 **Time Zone:** `{timezone}`",
}


def _allowed(event, user_id):
    return int(event.sender_id or 0) == int(user_id) or int(event.sender_id or 0) in client.ADMINS


@client.BotCommand(pattern=r"/setting")
async def settingpanel(event):
    user = await event.get_sender()
    text = client.getstrings(STRINGS)["setting"].format(name=client.functions.mention(user))
    await event.reply(text, buttons=setting_menu(user.id))


@client.Callback(data=r"SetRegion:(\d+)", onlysubs=False)
async def setregion(event):
    user_id = int(event.data_match.group(1).decode("utf-8"))
    if not _allowed(event, user_id):
        return await event.answer("These settings belong to another user.", alert=True)
    settings = client.DB.get_key(f"SETTING_{user_id}") or {}
    current = settings.get("DEFAULT_REGION", "---")
    buttons = []
    for name, timezone in client.functions.REGIONS.items():
        label = f"{'✓ ' if timezone == current else ''}{name}"
        buttons.append(Button.inline(label, data=f"SetDRegion:{user_id}:{name}"))
    buttons = client.functions.chunker(buttons, [2, 2])
    buttons.append([Button.inline("↩️ Back", data="BackBotMenu")])
    await event.edit(client.getstrings(STRINGS)["setregion"].format(region=current), buttons=buttons)


@client.Callback(data=r"SetDRegion:(\d+):(.+)", onlysubs=False)
async def setdefaultregion(event):
    user_id = int(event.data_match.group(1).decode("utf-8"))
    region = event.data_match.group(2).decode("utf-8")
    if not _allowed(event, user_id):
        return await event.answer("These settings belong to another user.", alert=True)
    timezone = client.functions.REGIONS.get(region)
    if not timezone:
        return await event.answer("Invalid time zone.", alert=True)
    settings = client.DB.get_key(f"SETTING_{user_id}") or {}
    settings["DEFAULT_REGION"] = timezone
    client.DB.set_key(f"SETTING_{user_id}", settings)
    await event.edit(
        client.getstrings(STRINGS)["setdregion"].format(region=region, timezone=timezone),
        buttons=setting_menu(user_id),
    )
