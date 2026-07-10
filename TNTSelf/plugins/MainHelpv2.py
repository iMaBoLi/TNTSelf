from TNTSelf import client
from telethon import types, Button
from .Variebels import VARIEBELS
import re
import random
import math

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
    "notfound": "**😕 Plugin** ( `{}` ) **Not Found!**\n\n**✾ Did you mean one of these?**",
    "notfound_none": "**😕 Plugin** ( `{}` ) **Not Found And No Similar Plugin Exists!**",
    "notplug": "✾ The Plugins In This Category Is Not Founded!",
    "main": "🌌 **TNT SELF ・ HELP CENTER**\n\n👤 {}\n📦 **{}** Plugins ・ 🗂 **{}** Categories ・ ⌨️ **{}** Commands\n\n✨ **Choose a category below to explore:**",
    "category": "🗂 **{} {}**\n🏠 Home ▸ {}\n\n👤 {}\n📍 Page **{}/{}**\n\n**✾ Select a plugin:**",
    "closehelp": "👋 **Help Panel Closed — See You Soon!**",
    "stats": "📊 **TNT SELF ・ STATISTICS**\n\n🗂 Categories: **{}**\n🧩 Plugins: **{}**\n⌨️ Commands: **{}**\n\n_Keep exploring, there's more than you think!_",
    "random_head": "🎲 **RANDOM DISCOVERY**\n🏠 Home ▸ Random\n\n",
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
        ["Chess"]
    ],
}

CATEGORYS["Variebels"] = list(client.functions.chunks(list(VARIEBELS.keys()), 2))

CEMOJIS = {
    "Setting": "⚙️", "Manage": "📊", "Tools": "🛠", "Practical": "🔧",
    "Usage": "📱", "Convert": "🔄", "Funs": "🎉", "Account": "👤",
    "Groups": "👥", "Pv": "💬", "Users": "🙋", "Games": "🎮", "Variebels": "📋"
}

PAGE_SIZE = 6  # rows per page inside a category


# ---------------------------------------------------------------------------
# Helper / calculation functions
# ---------------------------------------------------------------------------

def all_plugin_names():
    names = []
    for category in CATEGORYS:
        for row in CATEGORYS[category]:
            names.extend(row)
    return names


def total_plugins_count():
    return len(all_plugin_names())


def total_categories_count():
    return len(CATEGORYS)


def total_commands_count():
    return sum(len(client.HELP[p]["Commands"]) for p in client.HELP if p in client.HELP)


def search_category(plugin):
    for category in CATEGORYS:
        for rowplugins in CATEGORYS[category]:
            if plugin in rowplugins:
                return category
    return None


def paginate_rows(rows, page):
    total_pages = max(1, math.ceil(len(rows) / PAGE_SIZE))
    page = max(1, min(page, total_pages))
    start = (page - 1) * PAGE_SIZE
    end = start + PAGE_SIZE
    return rows[start:end], page, total_pages


def gethelp(plugin):
    info = client.HELP[plugin]
    category = search_category(plugin)
    cemoji = CEMOJIS.get(category, "🔹")

    text = f"{cemoji} **{plugin}**\n"
    text += f"🏠 Home ▸ {category} ▸ {plugin}\n"
    text += "⊱┈──────╌ ❈ ╌──────┈⊰\n"
    text += f"💡 {info['Help']}\n"
    text += "⊱┈──────╌ ❈ ╌──────┈⊰\n"

    total = len(info["Commands"])
    for i, command in enumerate(info["Commands"], start=1):
        cname = command.replace("{CMD}", client.CMD)
        ccname = cname.split(" ")[0]
        scname = "`" + cname.replace(" ", "` `") + "`"
        share = f"http://t.me/share/text?text={ccname}"

        text += f"\n**{i}.** [📎]({share}) {scname}\n"

        hcom = info["Commands"][command]
        if hcom:
            if "Help" in hcom:
                text += f"   ┗ 💬 {hcom['Help']}\n"
            if "Input" in hcom:
                for inp in hcom["Input"]:
                    inpinf = hcom["Input"][inp]
                    text += f"   ┗ ✏️ `{inp}` → __{inpinf}__\n"
            if "Getid" in hcom:
                text += f"   ┗ 🆔 __{hcom['Getid']}__\n"
            if "Reply" in hcom:
                replyes = " / ".join(f"__{r}__" for r in hcom["Reply"])
                text += f"   ┗ ↩️ {replyes}\n"
            if "Vars" in hcom:
                variebels = "".join(f"\n        `{var}`" for var in hcom["Vars"])
                text += f"   ┗ 📍 Variebels:{variebels}\n"
            if "Note" in hcom:
                text += f"   ┗ 📝 __{hcom['Note']}__\n"

        if i != total:
            text += "┈┄─ · ─┄┈\n"

    text += "\n⊱┈──────╌ ❈ ╌──────┈⊰"
    return text


def find_exact(query):
    query = query.split(" ")[0].lower()
    for plugin in client.HELP:
        if query == plugin.replace(" ", "").lower():
            return plugin
        for com in client.HELP[plugin]["Commands"]:
            comname = com.split(" ")[0].lower()
            if re.search(query, comname):
                return plugin
    return None


def find_similar(query, limit=8):
    query = query.split(" ")[0].lower()
    matches = []
    for plugin in client.HELP:
        plainname = plugin.replace(" ", "").lower()
        if query in plainname or plainname in query:
            matches.append(plugin)
    return matches[:limit]


# ---------------------------------------------------------------------------
# Shared UI builders
# ---------------------------------------------------------------------------

def main_menu_text():
    return client.getstrings(STRINGS)["main"].format(
        "{}", total_plugins_count(), total_categories_count(), total_commands_count()
    )


def main_menu_buttons():
    buttons = []
    for category in CATEGORYS:
        ccount = sum(len(row) for row in CATEGORYS[category])
        sname = CEMOJIS[category] + " " + category + f" ({ccount})"
        buttons.append(Button.inline(sname, data=f"GetCategory:{category}:1", color="blue"))
    buttons = client.functions.chunker(buttons, [2, 1])
    buttons.append([
        Button.inline("🎲 Random", data="HelpRandom", color="green"),
        Button.inline("📊 Stats", data="HelpStats", color="green"),
    ])
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")])
    return buttons


def category_buttons(category, page):
    rows, page, total_pages = paginate_rows(CATEGORYS[category], page)
    buttons = []
    if not rows:
        return buttons, page, total_pages
    for rowplugins in rows:
        rowbuttons = []
        for plugin in rowplugins:
            pname = f"• {plugin} •"
            rowbuttons.append(Button.inline(pname, data=f"GetHelp:{plugin}:{category}:{page}", color="blue"))
        buttons.append(rowbuttons)

    nav_row = []
    if total_pages > 1:
        if page > 1:
            nav_row.append(Button.inline("◀️ Prev", data=f"GetCategory:{category}:{page - 1}", color="blue"))
        nav_row.append(Button.inline(f"📄 {page}/{total_pages}", data="NoOp", color="grey"))
        if page < total_pages:
            nav_row.append(Button.inline("Next ▶️", data=f"GetCategory:{category}:{page + 1}", color="blue"))
    if nav_row:
        buttons.append(nav_row)

    buttons.append([
        Button.inline(client.STRINGS["inline"]["Back"], data="Help", color="green"),
        Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red"),
    ])
    return buttons, page, total_pages


# ---------------------------------------------------------------------------
# Command handler
# ---------------------------------------------------------------------------

@client.Command(command="Help ?(.*)?")
async def help(event):
    await event.edit(client.STRINGS["wait"])
    pname = event.pattern_match.group(1)
    if pname:
        plugin = find_exact(pname)
        if plugin:
            return await event.edit(gethelp(plugin))

        similar = find_similar(pname)
        if not similar:
            return await event.edit(client.getstrings(STRINGS)["notfound_none"].format(pname))

        text = client.getstrings(STRINGS)["notfound"].format(pname)
        buttons = []
        for plugin in similar:
            category = search_category(plugin) or "Setting"
            buttons.append([Button.inline(f"• {plugin} •", data=f"GetHelp:{plugin}:{category}:1", color="blue")])
        buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")])
        return await event.edit(text, buttons=buttons)
    else:
        res = await event.client.inline_query(client.bot.me.username, "Help")
        await res[0].click(event.chat_id)
        await event.delete()


# ---------------------------------------------------------------------------
# Inline entry point
# ---------------------------------------------------------------------------

@client.Inline(pattern="Help")
async def inlinehelp(event):
    text = main_menu_text().format(client.functions.mention(event.client.user.me))
    buttons = main_menu_buttons()
    await event.answer([event.builder.article("TNTSelf - Help", text=text, buttons=buttons)])


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------

@client.Callback(data=r"Help")
async def callhelp(event):
    text = main_menu_text().format(client.functions.mention(event.client.user.me))
    buttons = main_menu_buttons()
    await event.edit(text=text, buttons=buttons)


@client.Callback(data=r"NoOp")
async def noop(event):
    await event.answer()


@client.Callback(data=r"HelpStats")
async def helpstats(event):
    text = client.getstrings(STRINGS)["stats"].format(
        total_categories_count(), total_plugins_count(), total_commands_count()
    )
    buttons = [
        [Button.inline(client.STRINGS["inline"]["Back"], data="Help", color="green"),
         Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")],
    ]
    await event.edit(text=text, buttons=buttons)


@client.Callback(data=r"HelpRandom")
async def helprandom(event):
    plugin = random.choice(all_plugin_names())
    category = search_category(plugin) or "Setting"
    text = client.getstrings(STRINGS)["random_head"] + gethelp(plugin)
    buttons = [
        [Button.inline("🎲 Another One", data="HelpRandom", color="blue")],
        [Button.inline(client.STRINGS["inline"]["Back"], data=f"GetCategory:{category}:1", color="green"),
         Button.inline(client.STRINGS["inline"]["Home"], data="Help", color="green")],
        [Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")],
    ]
    await event.edit(text=text, buttons=buttons)


@client.Callback(data=r"GetCategory\:([^\:]+)\:(\d+)")
async def getcategory(event):
    category = str(event.data_match.group(1).decode('utf-8'))
    page = int(event.data_match.group(2).decode('utf-8'))

    if not CATEGORYS[category]:
        return await event.answer(client.getstrings(STRINGS)["notplug"], alert=True)

    buttons, page, total_pages = category_buttons(category, page)
    text = client.getstrings(STRINGS)["category"].format(
        CEMOJIS[category], category, category,
        client.functions.mention(event.client.user.me), page, total_pages
    )
    await event.edit(text=text, buttons=buttons)


@client.Callback(data=r"GetHelp\:([^\:]+)\:([^\:]+)\:(\d+)")
async def getplugin(event):
    plugin = event.data_match.group(1).decode('utf-8')
    category = event.data_match.group(2).decode('utf-8')
    page = event.data_match.group(3).decode('utf-8')
    text = gethelp(plugin)
    buttons = [
        [Button.inline(client.STRINGS["inline"]["Back"], data=f"GetCategory:{category}:{page}", color="green"),
         Button.inline(client.STRINGS["inline"]["Home"], data="Help", color="green")],
        [Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")],
    ]
    await event.edit(text=text, buttons=buttons)


@client.Callback(data=r"CloseHelp")
async def closehelp(event):
    text = client.getstrings(STRINGS)["closehelp"]
    await event.edit(text=text)