from TNTSelf import client
from telethon import functions, types, Button

__INFO__ = {
    "Category": "Setting",
    "Name": "Privacy",
    "Info": {
        "Help": "To Manage Privacy Settings for Telegram Account",
        "Commands": {
            "{CMD}Privacy": {
                "Help": "Change Privacy Settings",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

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
    "Phone": types.InputPrivacyKeyPhoneNumber(),
    "LastSeen": types.InputPrivacyKeyStatusTimestamp(),
    "Profile": types.InputPrivacyKeyProfilePhoto(),
    "Forward": types.InputPrivacyKeyForwards(),
    "Calls": types.InputPrivacyKeyPhoneCall(),
    "Invites": types.InputPrivacyKeyChatInvite(),
    "Bio": types.InputPrivacyKeyAbout(),
    "DFB": types.InputPrivacyKeyBirthday(),
}

PRMODS = {
    "Everybody": types.InputPrivacyValueAllowAll(),
    "My Contacts": types.InputPrivacyValueAllowContacts(),
    "Nobody": types.InputPrivacyValueDisallowAll(),
}

async def get_privacy_settings(sinclient):
    settings = {}
    for key, key_type in PRKEYS.items():
        result = await sinclient(functions.account.GetPrivacyRequest(key=key_type))
        if isinstance(result.rules[0], types.PrivacyValueAllowAll):
            settings[key] = "Everybody"
        elif isinstance(result.rules[0], types.PrivacyValueAllowContacts):
            settings[key] = "My Contacts"
        elif isinstance(result.rules[0], types.PrivacyValueDisallowAll):
            settings[key] = "Nobody"
    return settings

@client.Command(command="Privacy")
async def privacy_menu(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "Privacy")
    await res[0].click(event.chat_id)
    await event.delete()

async def get_privacy_buttons(event):
    settings = await get_privacy_settings(event.client.user)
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

@client.Callback(data=b"SetPrivacy:(.*):(.*)")
async def setprivacy(event):
    privacy = event.data_match.group(1).decode('utf-8')
    mode = event.data_match.group(2).decode('utf-8')
    await event.client.user(functions.account.SetPrivacyRequest(key=PRKEYS[privacy], rules=[PRMODS[mode]]))
    text = client.getstrings(STRINGS)["setprivacy"].format(PRIVACYS[privacy], mode)
    buttons = await get_privacy_buttons(event)
    await event.edit(text=text, buttons=buttons)

@client.Callback(data="ClosePrivacy")
async def closeprivacy(event):
    await event.edit(text=client.getstrings(STRINGS)["closeprivacy"])