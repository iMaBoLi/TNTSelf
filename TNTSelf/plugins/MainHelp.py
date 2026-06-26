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
                "<Name>" : "Name Of Plugin"
            },
        },
        "{CMD}Help -c": {
            "Help": "Show Categories Statistics",
        },
        "{CMD}Help -s <query>": {
            "Help": "Search Plugins",
            "Input": {
                "<query>" : "Search Term"
            },
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notfound": "**✾ The Plugin With Name** ( `{}` ) **Is Not Available!**",
    "notplug": "✾ The Plugins In This Category Is Not Founded!",
    "main": "**ᯓ Dear** ( {} )\n   **✾ Welcome To TNT Self Help!**\n      **✾ Please Select The Category You Want:**",
    "category": "**ᯓ Dear** ( {} )\n   **✾ Welcome To** ( `{}` ) **Category Help!**\n      **✾ Please Choose Plugin To Get Info:**",
    "closehelp": "**☻ The Help Panel Successfully Closed!**",
    "stats": "**📊 Help Statistics**\n\n**Total Plugins:** `{}`\n**Total Categories:** `{}`\n**Total Commands:** `{}`",
    "search": "**🔍 Search Results For:** `{}`\n\n**Found:** `{}` Plugins",
    "search_empty": "**❌ No Results Found For:** `{}`",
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

def search_category(plugin):
    for category in CATEGORYS:
        for rowplugins in CATEGORYS[category]:
            if plugin in rowplugins:
                return category
    return None

def get_plugin_count():
    count = 0
    for category in CATEGORYS:
        for row in CATEGORYS[category]:
            count += len(row)
    return count

def get_total_commands():
    total = 0
    for plugin in client.HELP:
        total += len(client.HELP[plugin]["Commands"])
    return total

def gethelp(plugin):
    info = client.HELP[plugin]
    text = f"%%**࿇ Plugin:** ( `{plugin}` )%%\n"
    category = search_category(plugin)
    text += f"%%**࿇ Category:** ( `{category}` )%%\n"
    text += f'%%**࿇ Help:** ( `{info["Help"]}` )%%\n'
    text += f"%%**࿇ Commands:** ( `{len(info['Commands'])}` )%%\n"
    text += "⊱┈───╌ ❈ ╌───┈⊰\n"
    for i, command in enumerate(info["Commands"]):
        cname = command.replace("{CMD}", client.CMD)
        ccname = cname.split(" ")[0]
        scname = "`" + cname.replace(" ", "` `") + "`"
        share = f"http://t.me/share/text?text={ccname}"
        text += f"\n[➜]({share}) : " + scname + "\n"
        if info["Commands"][command]:
            text += "\n"
            hcom = info["Commands"][command]
            if "Help" in hcom:
                text += "    **💡 Help:** `" + hcom["Help"] + "`\n"
            if "Input" in hcom:
                for inp in hcom["Input"]:
                    inpinf = hcom["Input"][inp]
                    text += f"    **✏️** `{inp}` : __{inpinf}__\n"
            if "Getid" in hcom:
                text += "    **🆔 GetID:** __" + hcom["Getid"] + "__\n"
            if "Reply" in hcom:
                replyes = ""
                for reply in hcom["Reply"]:
                    replyes += f"__{reply}__ - "
                replyes = replyes[:-3]
                text += "    **↩️ Reply:** " + replyes + "\n"
            if "Vars" in hcom:
                variebels = ""
                for var in hcom["Vars"]:
                    variebels += f"\n          `{var}`"
                text += "    **📍 Variebels:** " + variebels + "\n"
            if "Note" in hcom:
                text += "    **📝 Note:** __" + hcom["Note"] + "__\n"
        if len(info["Commands"]) != (i + 1):
            text += "\n┈━━═ ☆ ═━━┈\n"
    return text
    
def search_cmd(query):
    query = query.lower()
    results = []
    
    for plugin in client.HELP:
        plname = plugin.replace(" ", "").lower()
        if query in plname:
            if plugin not in results:
                results.append(plugin)
            continue
            
        for com in client.HELP[plugin]["Commands"]:
            com_name = com.split(" ")[0].lower()
            if query in com_name:
                if plugin not in results:
                    results.append(plugin)
                break
    
    return results if results else None

@client.Command(command="Help ?(.*)?")
async def help(event):
    await event.edit(client.STRINGS["wait"])
    pname = event.pattern_match.group(1)
    
    if pname:
        # Statistics
        if pname.strip() == "-c":
            total_plugins = get_plugin_count()
            total_categories = len(CATEGORYS)
            total_commands = get_total_commands()
            text = STRINGS["stats"].format(total_plugins, total_categories, total_commands)
            
            text += "\n\n**📈 Categories:**\n"
            for category in CATEGORYS:
                count = sum(len(row) for row in CATEGORYS[category])
                text += f"{CEMOJIS.get(category, '📁')} {category}: `{count}`\n"
            return await event.edit(text)
        
        # Search
        if pname.startswith("-s "):
            search_term = pname[3:].strip()
            results = search_cmd(search_term)
            
            if not results:
                return await event.edit(STRINGS["search_empty"].format(search_term))
            
            text = STRINGS["search"].format(search_term, len(results))
            for plugin in results:
                category = search_category(plugin)
                text += f"\n{CEMOJIS.get(category, '📁')} **{plugin}** `({category})`"
            return await event.edit(text)
        
        # Normal plugin help
        plugin = search_cmd(pname)
        if not plugin:
            return await event.edit(STRINGS["notfound"].format(pname))
        
        if len(plugin) > 1:
            text = f"**🔍 Multiple Results For** `{pname}`:\n\n"
            for pl in plugin:
                category = search_category(pl)
                text += f"• **{pl}** `({category})`\n"
            text += "\n**💡 Please enter full plugin name.**"
            return await event.edit(text)
        
        text = gethelp(plugin[0])
        return await event.edit(text)
    
    else:
        res = await event.client.inline_query(client.bot.me.username, "Help")
        await res[0].click(event.chat_id)
        await event.delete()

@client.Inline(pattern="Help")
async def inlinehelp(event):
    text = client.getstrings(STRINGS)["main"].format(client.functions.mention(event.client.user.me))
    buttons = []
    for category in CATEGORYS:
        count = sum(len(row) for row in CATEGORYS[category])
        sname = f"{CEMOJIS[category]} {category} ({count})"
        buttons.append(Button.inline(sname, data=f"GetCategory:{category}", color="blue"))
    buttons = client.functions.chunker(buttons, [2,1])
    buttons.append([Button.inline("📊 Stats", data="HelpStats")])
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")])
    await event.answer([event.builder.article("TNTSelf - Help", text=text, buttons=buttons)])

@client.Callback(data=r"Help")
async def callhelp(event):
    text = client.getstrings(STRINGS)["main"].format(client.functions.mention(event.client.user.me))
    buttons = []
    for category in CATEGORYS:
        count = sum(len(row) for row in CATEGORYS[category])
        sname = f"{CEMOJIS[category]} {category} ({count})"
        buttons.append(Button.inline(sname, data=f"GetCategory:{category}", color="blue"))
    buttons = client.functions.chunker(buttons, [2,1])
    buttons.append([Button.inline("📊 Stats", data="HelpStats")])
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")])
    await event.edit(text=text, buttons=buttons)

@client.Callback(data=r"HelpStats")
async def helpstats(event):
    total_plugins = get_plugin_count()
    total_categories = len(CATEGORYS)
    total_commands = get_total_commands()
    
    text = STRINGS["stats"].format(total_plugins, total_categories, total_commands)
    text += "\n\n**📈 Categories:**\n"
    for category in CATEGORYS:
        count = sum(len(row) for row in CATEGORYS[category])
        percentage = (count / total_plugins) * 100 if total_plugins > 0 else 0
        bar = "█" * int(percentage // 5) + "░" * (20 - int(percentage // 5))
        text += f"{CEMOJIS.get(category, '📁')} {category}: `{count}` {bar} {percentage:.1f}%\n"
    
    buttons = [
        [Button.inline("🔙 Back", data="Help", color="green")],
        [Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")]
    ]
    await event.edit(text=text, buttons=buttons)

@client.Callback(data=r"GetCategory\:(.*)")
async def getcategory(event):
    category = str(event.data_match.group(1).decode('utf-8'))
    buttons = []
    if not CATEGORYS[category]:
        return await event.answer(client.getstrings(STRINGS)["notplug"], alert=True)
    
    plugin_count = sum(len(row) for row in CATEGORYS[category])
    
    for rowplugins in CATEGORYS[category]:
        rowbuttons = []
        for plugin in rowplugins:
            pname = f"• {plugin} •"
            rowbuttons.append(Button.inline(pname, data=f"GetHelp:{plugin}:{category}"))
        buttons.append(rowbuttons)
    buttons.append([Button.inline(client.STRINGS["inline"]["Back"], data="Help"), Button.inline("📊 Stats", data="HelpStats")])
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")])
    text = client.getstrings(STRINGS)["category"].format(client.functions.mention(event.client.user.me), category)
    await event.edit(text=text, buttons=buttons)

@client.Callback(data=r"GetHelp\:(.*)\:(.*)")
async def getplugin(event):
    plugin = event.data_match.group(1).decode('utf-8')
    category = event.data_match.group(2).decode('utf-8')
    text = gethelp(plugin)
    buttons = [
        [Button.inline(client.STRINGS["inline"]["Back"], data=f"GetCategory:{category}", color="green"), Button.inline(client.STRINGS["inline"]["Home"], data="Help", color="green")],
        [Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")],
    ]
    await event.edit(text=text, buttons=buttons)
    
@client.Callback(data=r"CloseHelp")
async def closehelp(event):
    text = client.getstrings(STRINGS)["closehelp"]
    await event.edit(text=text)