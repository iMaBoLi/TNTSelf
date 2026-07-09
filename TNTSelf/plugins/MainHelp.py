from TNTSelf import client
from telethon import types, Button
from .Variebels import VARIEBELS
import re

__NAME__ = "Help"
__INFO__ = {
    "Help": "To Get Help About Self Commands!",
    "Commands": {
        "{CMD}Help": {
            "Help": "To Get Help Panel",
        },
        "{CMD}Help <Name>": {
            "Help": "To Get Help Of Plugin",
            "Input": {
                "<Name>": "Name Of Plugin"
            },
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notfound": "┌─「 NOT FOUND 」\n│\n│  No plugin matches: `{}`\n│  Try a shorter or more specific keyword.\n└──────────────",
    "notplug": "┌─「 EMPTY 」\n│\n│  This category has no plugins yet.\n└──────────────",
    "main": (
        "┌─「 TNT · SELF 」\n"
        "│\n"
        "│  Welcome, {0}\n"
        "│  Select a category to browse its plugins.\n"
        "│\n"
        "│  Categories · {1}\n"
        "│  Plugins    · {2}\n"
        "└──────────────"
    ),
    "category": (
        "┌─「 {1} 」\n"
        "│\n"
        "│  Home / {1}\n"
        "│  {0}, choose a plugin to view its docs.\n"
        "│\n"
        "│  Plugins · {2}\n"
        "└──────────────"
    ),
    "closehelp": "┌─「 CLOSED 」\n│\n│  Help panel closed. Call it again anytime.\n└──────────────",
}

CATEGORYS = {
    "Setting": [
        ["Help", "Panel"],
        ["Self", "Bot"],
        ["Ping"],
        ["Lists", "Manage"],
        ["Realm", "BackUp"],
        ["Save", "Similar", "Privacy"],
    ],
    "Manage": [
        ["Quick"],
        ["Spector"],
        ["Calculator"],
        ["White", "Black"],
        ["MarkRead"],
        ["Monshi", "Monshi Pv", "Offline Monshi"],
        ["Enemy", "Foshs"],
        ["Auto", "Love", "Echo"],
        ["Timer", "Until"],
    ],
    "Tools": [
        ["Unzip", "Translate", "Time"],
        ["Gemini", "Shazam"],
        ["Currency Price", "Crypto Price"],
        ["Gold Price", "Coin Price"],
        ["PDF To Image", "QrCode", "Upload Site"],
        ["SpeechText", "RemoveBg", "Ocr"],
        ["Logo"],
        ["Image Slicer", "Screen Shot"],
        ["Ai Image"],
        ["Weather", "Country Info"],
        ["Digikala"],
        ["Pinterest", "Unsplash", "Pixabay"],
    ],
    "Practical": [
        ["Action", "Copy Action"],
        ["Edit Modes"],
        ["Anti Forward", "Anti Edit", "Auto Edit"],
        ["Smart Edit"],
        ["Auto Delete", "Auto Translate"],
        ["Get Content"],
        ["Reaction", "Repeat", "Replace"],
        ["Emoji", "Poker"],
    ],
    "Usage": [
        ["Youtube", "Instagram", "Github"],
        ["Aparat", "iMDb"],
        ["SoundCloud", "Spotify"],
        ["Google Search", "Google Play"],
        ["Football", "News"],
        ["Trim Video", "Trim Audio", "Video Shot"],
        ["Extract Audio"],
        ["Edit Duration", "Music Info"],
        ["Tron Checker", "Rotater", "Convert Date"],
        ["Cover File"],
    ],
    "Convert": [
        ["Convert Video", "Convert Photo"],
        ["Filter Photo", "Filter Video"],
        ["Collage Photo", "Combine Photo"],
        ["ReSize Photo"],
        ["Bw Photo", "Invert Photo", "Color Photo"],
        ["Flip Photo", "Round Photo", "Swirl Photo"],
        ["Instagram Filter"],
    ],
    "Funs": [
        ["Bank Card", "Wikipedia"],
        ["Poem"],
        ["FakeMail", "Password"],
        ["Number To Word"],
        ["Sign", "Copy Sticker"],
        ["Len", "Contact", "Emojis"],
        ["Fake Contact"],
    ],
    "Account": [
        ["My Info", "Share Me"],
        ["Edit Profile", "Set Profile"],
        ["Random Music"],
        ["Clean Blocks"],
        ["Name Time", "Bio Time"],
        ["My Stickers"],
        ["Left", "Chats Count"],
        ["Del Profiles", "Clean Profiles"],
        ["Add Contacts", "Del Contacts"],
        ["Clean Gifs", "Clean Stickers"],
        ["Global Search", "Online"],
    ],
    "Groups": [
        ["Chat Info"],
        ["Ban", "Kick", "Mute"],
        ["Get Joins", "Get Lefts"],
        ["Get Users"],
        ["Chat Stories", "Invite VC"],
        ["Stats", "Search"],
        ["Delete Msg", "Clean Between"],
        ["Welcome", "GoodBy", "Comment"],
        ["Slow Mode"],
        ["Auto Join", "Auto Leave"],
        ["Channel Sign"],
    ],
    "Pv": [
        ["MutePv", "LockPv"],
        ["Anti Spam"],
        ["Media Save", "Timer Save"],
        ["Clean Medias"],
        ["Filter Pv"],
        ["Pv Mute"],
    ],
    "Users": [
        ["User Info"],
        ["Get Profiles", "Get Stories"],
        ["Copy Profile"],
    ],
    "Games": [
        ["Doz"],
        ["4inARow"],
        ["Chess"],
    ],
}

CATEGORYS["Variebels"] = list(client.functions.chunks(list(VARIEBELS.keys()), 2))

CICONS = {
    "Setting": "◆", "Manage": "◆", "Tools": "◆", "Practical": "◆",
    "Usage": "◆", "Convert": "◆", "Funs": "◆", "Account": "◆",
    "Groups": "◆", "Pv": "◆", "Users": "◆", "Games": "◆", "Variebels": "◆",
}


def category_count(category):
    return sum(len(row) for row in CATEGORYS[category])


def total_plugins():
    return sum(category_count(c) for c in CATEGORYS)


def search_category(plugin):
    for category in CATEGORYS:
        for rowplugins in CATEGORYS[category]:
            if plugin in rowplugins:
                return category
    return None


def gethelp(plugin):
    info = client.HELP[plugin]
    category = search_category(plugin)

    text = f"┌─「 {plugin.upper()} 」\n"
    text += "│\n"
    text += f"│  Home / {category} / {plugin}\n"
    text += f"│  {info['Help']}\n"
    text += "└──────────────\n\n"

    commands = list(info["Commands"].items())
    for i, (command, hcom) in enumerate(commands, start=1):
        cname = command.replace("{CMD}", client.CMD)
        ccname = cname.split(" ")[0]
        scname = "`" + cname.replace(" ", "` `") + "`"
        share = f"http://t.me/share/text?text={ccname}"

        text += f"[{i}]({share}) {scname}\n"

        if hcom:
            if "Help" in hcom:
                text += f"     Description : __{hcom['Help']}__\n"
            if "Input" in hcom:
                for inp, inpinf in hcom["Input"].items():
                    text += f"     Input `{inp}` : __{inpinf}__\n"
            if "Getid" in hcom:
                text += f"     GetID : __{hcom['Getid']}__\n"
            if "Reply" in hcom:
                replyes = " / ".join(f"__{r}__" for r in hcom["Reply"])
                text += f"     Reply to : {replyes}\n"
            if "Vars" in hcom:
                variebels = "".join(f"\n         - `{v}`" for v in hcom["Vars"])
                text += f"     Variables :{variebels}\n"
            if "Note" in hcom:
                text += f"     Note : __{hcom['Note']}__\n"

        if i != len(commands):
            text += "\n"

    return text


def search_cmd(query):
    query = query.split(" ")[0].lower()
    for plugin in client.HELP:
        plname = plugin.replace(" ", "").lower()
        if query == plname:
            return plugin
        for com in client.HELP[plugin]["Commands"]:
            com = com.split(" ")[0].lower()
            if re.search(query, com):
                return plugin
    return None


@client.Command(command="Help ?(.*)?")
async def help(event):
    await event.edit(client.STRINGS["wait"])
    pname = event.pattern_match.group(1)
    if pname:
        plugin = search_cmd(pname)
        if not plugin:
            return await event.edit(client.getstrings(STRINGS)["notfound"].format(pname))
        text = gethelp(plugin)
        return await event.edit(text)
    else:
        res = await event.client.inline_query(client.bot.me.username, "Help")
        await res[0].click(event.chat_id)
        await event.delete()


def build_main_menu(event):
    text = client.getstrings(STRINGS)["main"].format(
        client.functions.mention(event.client.user.me),
        len(CATEGORYS),
        total_plugins(),
    )
    buttons = []
    for category in CATEGORYS:
        sname = f"{CICONS[category]} {category} ({category_count(category)})"
        buttons.append(Button.inline(sname, data=f"GetCategory:{category}", color="blue"))
    buttons = client.functions.chunker(buttons, [2, 1])
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")])
    return text, buttons


@client.Inline(pattern="Help")
async def inlinehelp(event):
    text, buttons = build_main_menu(event)
    await event.answer([event.builder.article("TNT Self · Help", text=text, buttons=buttons)])


@client.Callback(data=r"Help")
async def callhelp(event):
    text, buttons = build_main_menu(event)
    await event.edit(text=text, buttons=buttons)


@client.Callback(data=r"GetCategory\:(.*)")
async def getcategory(event):
    category = str(event.data_match.group(1).decode('utf-8'))
    if not CATEGORYS[category]:
        return await event.answer(client.getstrings(STRINGS)["notplug"], alert=True)

    buttons = []
    for rowplugins in CATEGORYS[category]:
        rowbuttons = []
        for plugin in rowplugins:
            rowbuttons.append(Button.inline(plugin, data=f"GetHelp:{plugin}:{category}", color="blue"))
        buttons.append(rowbuttons)
    buttons.append([
        Button.inline(client.STRINGS["inline"]["Back"], data="Help", color="green"),
        Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red"),
    ])

    text = client.getstrings(STRINGS)["category"].format(
        client.functions.mention(event.client.user.me), category, category_count(category)
    )
    await event.edit(text=text, buttons=buttons)


@client.Callback(data=r"GetHelp\:(.*)\:(.*)")
async def getplugin(event):
    plugin = event.data_match.group(1).decode('utf-8')
    category = event.data_match.group(2).decode('utf-8')
    text = gethelp(plugin)
    buttons = [
        [
            Button.inline(client.STRINGS["inline"]["Back"], data=f"GetCategory:{category}", color="green"),
            Button.inline(client.STRINGS["inline"]["Home"], data="Help", color="green"),
        ],
        [Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")],
    ]
    await event.edit(text=text, buttons=buttons)


@client.Callback(data=r"CloseHelp")
async def closehelp(event):
    text = client.getstrings(STRINGS)["closehelp"]
    await event.edit(text=text)
