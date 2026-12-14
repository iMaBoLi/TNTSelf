from TNTSelf import client
from pyrogram import enums, types
from TNTSelf.compat import Button

__NAME__ = "Privacy"
__INFO__ = {
    "Help": "To Manage Privacy Settings for Telegram Account",
    "Commands": {
        "{CMD}Privacy": {
            "Help": "Change Privacy Settings"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "menu": "**{STR} Welcome To Privacy Settings Menu:**\n\n**{STR} Choose An Options To Change Privacy Settings:**",
    "setprivacy": "**{STR} The Privacy Setting** ( `{}` ) **Was Set To:** ( `{}` )\n\n**{STR} Choose An Options To Change Privacy Settings:**",
    "closeprivacy":  "**{STR} The Privacy Panel Successfuly Closed!**",
}

PRIVACYS = {
    "Phone": "Phone Number",
    "LastSeen": "Last Seen & Online",
    "Profile": "Profile Photos",
    "Forward": "Forwarded Messages",
    "Calls": "Calls",
    "Invites": "Invites",
    "Bio": "Bio",
    "DFB": "Date Of Birth",
}

PRKEYS = {
    "Phone": enums.PrivacyKey.PHONE_NUMBER,
    "LastSeen": enums.PrivacyKey.STATUS,
    "Profile": enums.PrivacyKey.PROFILE_PHOTO,
    "Forward": enums.PrivacyKey.FORWARDS,
    "Calls": enums.PrivacyKey.PHONE_CALL,
    "Invites": enums.PrivacyKey.CHAT_INVITE,
    "Bio": enums.PrivacyKey.ABOUT,
    "DFB": enums.PrivacyKey.BIRTHDAY,
}

PRMODS = {
    "Everybody": types.InputPrivacyRuleAllowAll(),
    "My Contacts": types.InputPrivacyRuleAllowContacts(),
    "Nobody": types.InputPrivacyRuleDisallowAll(),
}

async def get_privacy_settings(sinclient):
    settings = {}
    for key, key_type in PRKEYS.items():
        settings[key] = "Nobody"
        try:
            rules = await sinclient.get_privacy(key_type)
        except Exception:
            continue
        kinds = [rule.type for rule in rules]
        if enums.PrivacyRuleType.ALLOW_ALL in kinds:
            settings[key] = "Everybody"
        elif enums.PrivacyRuleType.ALLOW_CONTACTS in kinds:
            settings[key] = "My Contacts"
    return settings

@client.Command(command="Privacy")
async def privacy_menu(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "Privacy")
    await res[0].click(event.chat_id)
    await event.delete()

async def get_privacy_buttons(event):
    settings = await get_privacy_settings(event.user)
    buttons = []
    for privacy in PRIVACYS:
        sname = "• " + PRIVACYS[privacy] + ": ⤵️"
        buttons.append([Button.inline(sname, data=f"Empty:{privacy}")])
        sbuttons = []
        for mode in PRMODS:
            prmode = client.STRINGS["inline"]["On"] if settings[privacy] == mode else client.STRINGS["inline"]["Off"]
            mname = mode + " " + prmode
            sbuttons.append(Button.inline(mname, data=f"SetPrivacy:{privacy}:{mode}"))
        buttons.append(sbuttons)
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="ClosePrivacy")])
    return buttons

@client.Inline(pattern="Privacy")
async def inlineprivacy(event):
    text = client.getstrings(STRINGS)["menu"]
    buttons = await get_privacy_buttons(event)
    await event.answer([event.builder.article("TNTSelf - Privacy", text=text, buttons=buttons)])

@client.Callback(data="SetPrivacy:(.*):(.*)")
async def setprivacy(event):
    privacy = event.data_match.group(1).decode('utf-8')
    mode = event.data_match.group(2).decode('utf-8')
    await event.user.set_privacy(PRKEYS[privacy], [PRMODS[mode]])
    text = client.getstrings(STRINGS)["setprivacy"].format(PRIVACYS[privacy], mode)
    buttons = await get_privacy_buttons(event)
    await event.edit(text=text, buttons=buttons)

@client.Callback(data="ClosePrivacy")
async def closeprivacy(event):
    await event.edit(text=client.getstrings(STRINGS)["closeprivacy"])