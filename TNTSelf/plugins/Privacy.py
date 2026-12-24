import asyncio

from pyrogram import enums, types

from TNTSelf import client
from TNTSelf.compat import Button

__NAME__ = "Privacy"
__INFO__ = {
    "Help": "Manage Every Telegram Privacy Setting From One Panel, With Presets, Backup / Restore And A Text Status.",
    "Commands": {
        "{CMD}Privacy": {"Help": "Open The Privacy Panel (Settings, Presets, Backup / Restore)."},
        "{CMD}PrivacyStatus": {"Help": "Show All Privacy Settings As Text."},
        "{CMD}PrivSet <Setting> <Everybody|Contacts|Nobody>": {
            "Help": "Change One Setting Quickly, e.g. PrivSet LastSeen Nobody",
            "Vars": ["Phone", "LastSeen", "Profile", "Forward", "Calls", "P2P", "Invites", "Bio", "DFB", "Voice", "Gifts", "FindByPhone"],
        },
        "{CMD}PrivPreset <Max|Open>": {"Help": "Apply A Preset: Max = Hide Almost Everything, Open = Show Everything."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "menu": "**{STR} Welcome To Privacy Settings Menu:**\n\n**{STR} Choose A Setting To Change It:**",
    "setprivacy": "**{STR} The Privacy Setting** ( `{}` ) **Was Set To:** ( `{}` )\n\n**{STR} Choose A Setting To Change It:**",
    "closeprivacy": "**{STR} The Privacy Panel Successfuly Closed!**",
}

PRIVACYS = {
    "Phone": "Phone Number",
    "LastSeen": "Last Seen & Online",
    "Profile": "Profile Photos",
    "Forward": "Forwarded Messages",
    "Calls": "Calls",
    "P2P": "Peer-to-Peer Calls",
    "Invites": "Invites",
    "Bio": "Bio",
    "DFB": "Date Of Birth",
    "Voice": "Voice Messages",
    "Gifts": "Gifts",
    "FindByPhone": "Find Me By Number",
}
ICONS = {"Phone": "📞", "LastSeen": "👁", "Profile": "🖼", "Forward": "↪️", "Calls": "☎️", "P2P": "🔗", "Invites": "👥",
         "Bio": "📝", "DFB": "🎂", "Voice": "🎙", "Gifts": "🎁", "FindByPhone": "🔎"}


def _key(name):
    return getattr(enums.PrivacyKey, name, None)


PRKEYS = {k: _key(v) for k, v in {
    "Phone": "PHONE_NUMBER", "LastSeen": "STATUS", "Profile": "PROFILE_PHOTO", "Forward": "FORWARDS", "Calls": "PHONE_CALL",
    "P2P": "PHONE_P2P", "Invites": "CHAT_INVITE", "Bio": "ABOUT", "DFB": "BIRTHDAY", "Voice": "VOICE_MESSAGES",
    "Gifts": "GIFTS", "FindByPhone": "ADDED_BY_PHONE"}.items()}
PRKEYS = {k: v for k, v in PRKEYS.items() if v is not None}  # skip keys an older library lacks
CONTACTS_ONLY = {"FindByPhone"}  # Telegram allows only Everybody / My Contacts here
MODE_ICON = {"Everybody": "🌐", "My Contacts": "👤", "Nobody": "🔒"}
MODE_ALIAS = {"everybody": "Everybody", "all": "Everybody", "everyone": "Everybody", "contacts": "My Contacts",
              "mycontacts": "My Contacts", "my contacts": "My Contacts", "nobody": "Nobody", "none": "Nobody"}
SETTING_ALIAS = {name.lower(): name for name in PRIVACYS}
SETTING_ALIAS.update({"online": "LastSeen", "seen": "LastSeen", "photo": "Profile", "photos": "Profile", "birthday": "DFB",
                      "forwards": "Forward", "voicemessages": "Voice", "number": "Phone", "phonenumber": "Phone"})


def _rule(mode):
    return {"Everybody": types.InputPrivacyRuleAllowAll, "My Contacts": types.InputPrivacyRuleAllowContacts,
            "Nobody": types.InputPrivacyRuleDisallowAll}[mode]()


async def _one(account, key_type):
    try:
        rules = await account.get_privacy(key_type)
    except Exception:
        return "Nobody"
    kinds = [rule.type for rule in rules]
    if enums.PrivacyRuleType.ALLOW_ALL in kinds:
        return "Everybody"
    if enums.PrivacyRuleType.ALLOW_CONTACTS in kinds:
        return "My Contacts"
    return "Nobody"


async def get_privacy_settings(account):
    names = list(PRKEYS)
    values = await asyncio.gather(*[_one(account, PRKEYS[n]) for n in names])
    return dict(zip(names, values))


async def _apply(account, name, mode):
    if name in CONTACTS_ONLY and mode == "Nobody":
        mode = "My Contacts"
    await account.set_privacy(PRKEYS[name], [_rule(mode)])
    return mode


def _close_row():
    return [Button.inline(client.STRINGS["inline"]["Close"], data="ClosePrivacy")]


async def main_buttons(event):
    settings = await get_privacy_settings(event.user)
    items = [Button.inline(f"{ICONS.get(n, '•')} {PRIVACYS[n]} {MODE_ICON[settings[n]]}", data=f"PrivItem:{n}") for n in PRKEYS]
    rows = list(client.functions.chunks(items, 2))
    rows.append([Button.inline("🔒 Max Privacy", data="PrivPreset:max"), Button.inline("🌐 Open All", data="PrivPreset:open")])
    rows.append([Button.inline("💾 Backup", data="PrivBackup"), Button.inline("♻️ Restore", data="PrivRestore"),
                 Button.inline("🔄 Refresh", data="PrivMenu")])
    rows.append(_close_row())
    return rows


@client.Command(command="Privacy")
async def privacy_menu(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "Privacy")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="Privacy")
async def inlineprivacy(event):
    buttons = await main_buttons(event)
    await event.answer([event.builder.article("TNTSelf - Privacy", text=client.getstrings(STRINGS)["menu"], buttons=buttons)])


@client.Callback(data="PrivMenu")
async def privmenu(event):
    await event.edit(text=client.getstrings(STRINGS)["menu"], buttons=await main_buttons(event))


@client.Callback(data=r"PrivItem:(\w+)")
async def privitem(event):
    name = event.data_match.group(1).decode()
    if name not in PRKEYS:
        return await event.answer("Unknown Setting.", alert=True)
    current = await _one(event.user, PRKEYS[name])
    modes = ["Everybody", "My Contacts"] + ([] if name in CONTACTS_ONLY else ["Nobody"])
    rows = [[Button.inline(f"{MODE_ICON[m]} {m} {client.STRINGS['inline']['On'] if m == current else client.STRINGS['inline']['Off']}",
                           data=f"SetPrivacy:{name}:{m}") for m in modes[:2]]]
    if len(modes) > 2:
        rows.append([Button.inline(f"{MODE_ICON['Nobody']} Nobody {client.STRINGS['inline']['On'] if current == 'Nobody' else client.STRINGS['inline']['Off']}",
                                   data=f"SetPrivacy:{name}:Nobody")])
    rows.append([Button.inline(client.STRINGS["inline"]["Back"], data="PrivMenu")] + _close_row())
    await event.edit(text=f"{ICONS.get(name, '•')} **{PRIVACYS[name]}**\n\n**֍ Current:** `{current}`\n\nWho Can See / Use This?", buttons=rows)


@client.Callback(data="SetPrivacy:(.*):(.*)")
async def setprivacy(event):
    name = event.data_match.group(1).decode("utf-8")
    mode = event.data_match.group(2).decode("utf-8")
    if name not in PRKEYS or mode not in MODE_ICON:
        return await event.answer("Invalid Option.", alert=True)
    try:
        mode = await _apply(event.user, name, mode)
    except Exception as exc:
        return await event.answer("Failed: " + str(exc)[:150], alert=True)
    text = client.getstrings(STRINGS)["setprivacy"].format(PRIVACYS[name], mode)
    await event.edit(text=text, buttons=await main_buttons(event))


async def _preset(account, preset):
    out = {}
    for name in PRKEYS:
        if preset == "open":
            mode = "Everybody"
        else:  # max: contacts only for the things you may still need, nobody for the rest
            mode = "My Contacts" if name in ("Calls", "Invites", "Voice", "Forward", "Profile", "Bio", "DFB", "Gifts", "LastSeen", "P2P", "FindByPhone") else "Nobody"
            if name == "P2P":
                mode = "Nobody"
        try:
            out[name] = await _apply(account, name, mode)
        except Exception:
            continue
    return out


@client.Callback(data=r"PrivPreset:(max|open)")
async def privpreset(event):
    preset = event.data_match.group(1).decode()
    await event.answer("Applying ...")
    done = await _preset(event.user, preset)
    text = f"**֍ {'🔒 Max Privacy' if preset == 'max' else '🌐 Open'} Preset Applied** ({len(done)} Settings)\n\n" + client.getstrings(STRINGS)["menu"]
    await event.edit(text=text, buttons=await main_buttons(event))


@client.Callback(data="PrivBackup")
async def privbackup(event):
    settings = await get_privacy_settings(event.user)
    event.user.DB.set_key("PRIVACY_BACKUP", settings)
    await event.answer("Privacy Backup Saved ✅", alert=True)


@client.Callback(data="PrivRestore")
async def privrestore(event):
    backup = event.user.DB.get_key("PRIVACY_BACKUP")
    if not isinstance(backup, dict) or not backup:
        return await event.answer("No Backup Saved Yet.", alert=True)
    count = 0
    for name, mode in backup.items():
        if name in PRKEYS and mode in MODE_ICON:
            try:
                await _apply(event.user, name, mode)
                count += 1
            except Exception:
                pass
    await event.edit(text=f"**֍ Restored** `{count}` **Settings From Backup.**\n\n" + client.getstrings(STRINGS)["menu"], buttons=await main_buttons(event))


@client.Callback(data="ClosePrivacy")
async def closeprivacy(event):
    await event.edit(text=client.getstrings(STRINGS)["closeprivacy"])


# ---- text commands -------------------------------------------------------------
@client.Command(command="PrivacyStatus")
async def privacystatus(event):
    await event.edit(client.STRINGS["wait"])
    settings = await get_privacy_settings(event.client)
    lines = ["**֍ Privacy Status**\n"]
    for name in PRKEYS:
        lines.append(f"{ICONS.get(name, '•')} **{PRIVACYS[name]}:** {MODE_ICON[settings[name]]} `{settings[name]}`")
    await event.edit("\n".join(lines))


@client.Command(command=r"PrivSet (\w+) (\w+(?: \w+)?)")
async def privset(event):
    await event.edit(client.STRINGS["wait"])
    name = SETTING_ALIAS.get(event.pattern_match.group(1).lower())
    mode = MODE_ALIAS.get(event.pattern_match.group(2).lower())
    if not name or name not in PRKEYS or not mode:
        return await event.edit("**֍ Usage:** `PrivSet <Setting> <Everybody|Contacts|Nobody>`\n**֍ Settings:** " + ", ".join(f"`{n}`" for n in PRKEYS))
    try:
        mode = await _apply(event.client, name, mode)
    except Exception as exc:
        return await event.edit("**֍ Failed:** `" + str(exc)[:150] + "`")
    await event.edit(f"{ICONS.get(name, '•')} **{PRIVACYS[name]}** → {MODE_ICON[mode]} `{mode}`")


@client.Command(command=r"PrivPreset (Max|Open)")
async def privpresetcmd(event):
    await event.edit(client.STRINGS["wait"])
    preset = event.pattern_match.group(1).lower()
    done = await _preset(event.client, preset)
    await event.edit(f"**֍ {'🔒 Max Privacy' if preset == 'max' else '🌐 Open'} Preset Applied** (`{len(done)}` Settings).")
