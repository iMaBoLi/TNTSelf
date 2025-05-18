from TNTSelf import client
from telethon import Button
from .Variebels import VARIEBELS
import re

__INFO__ = {
    "Category": "Setting",
    "Name": "Help",
    "Info": {
        "Help": "To Get Help About Self Commands!",
        "Commands": {
            "{CMD}Help": {
                "Help": "To Get Help Panel!",
            },
            "{CMD}Help <Name>": {
               "Help": "To Get Help Of Plugin",
                "Input": {
                    "<Name>" : "Name Of Plugin"
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "notfound": "⚠️ Plugin `{}` not found",
    "notplug": "⚠️ No plugins in this category",
    "main": "👋 Hi, {}\nChoose a category:",
    "category": "📂 {}\nSelect a plugin:",
    "closehelp": "✅ Closed",
}

CATEGORYS = {
    "Setting": [
        "Help", "Panel", "Self", "Lists", "Manage", "Save", "Realm", 
        "BackUp", "Privacy", "Similar", "Ping"
    ],
    "Manage": [
        "Quick", "Spector", "Save", "Auto", "Love", "Calculator", 
        "White", "Black", "MarkRead", "Monshi", "Monshi Pv", 
        "Offline Monshi", "Enemy", "Foshs", "Echo", "Timer", "Until"
    ],
    "Tools": [
        "Translate", "Time",
        "Currency Price", "Crypto Price", "Gold Price", "Coin Price",
        "PDF To Image", "Unzip", "QrCode", 
        "Upload Site", "SpeechText", "RemoveBg", "Ocr", "Logo", 
        "Image Slicer", "Screen Shot", "Ai Image", "Country Info",
        "Digikala", "Pinterest", "Unsplash", "Pixabay",
    ],
    "Practical": [
        "Action", "Copy Action", "Edit Modes", "Anti Forward", 
        "Anti Edit", "Auto Edit", "Auto Delete", "Auto Translate", 
        "Get Content", "Reaction", "Repeat", "Replace", "Emoji", "Poker"
    ],
    "Usage": [
        "Youtube", "Instagram", "Aparat", "SoundCloud", "Spotify",
        "Github", "Google Search", "Google Play", "Football", "News", 
        "Cover File", "Trim Video", "Trim Audio", "Video Shot", 
        "Extract Audio", "Edit Duration", "Music Info", "Rotater", "Convert Date",
    ],
    "Convert": [
        "Convert Video", "Convert Photo", "Color Photo", "Filter Video", 
        "Filter Photo", "Instagram Filter", "Collage Photo", "Combine Photo", "Bw Photo", 
        "Invert Photo", "Flip Photo", "Round Photo", "Swirl Photo",
    ],
    "Funs": [
        "Bank Card", "Wikipedia", "Azan", "Poem", "Faal", "Joke", 
        "Danestani", "FakeMail", "Password", "Number To Word", "Sign", 
        "Copy Sticker", "Len", "Contact", "Emojis", "Tablo", "Fake Contact",
    ],
    "Account": [
        "Edit Profile", "Set Profile", "My Info", "Name Time", 
        "Bio Time", "My Stickers", "Share Me", "Left", "Online", 
        "Chats Count", "Del Profiles", "Clean Profiles", "Add Contacts", 
        "Delete Contacts"
    ],
    "Groups": [
        "Ban", "Kick", "Mute", "Get Joins", "Get Lefts", "Get Users", 
        "Chat Info", "Chat Stories", "Stats", "Search", "Delete Msg", "Clean Between", 
        "Welcome", "GoodBy", "Comment", "Slow Mode", "Auto Join", "Auto Leave"
    ],
    "Pv": [
        "MutePv", "LockPv", "Anti Spam", "Media Save", "Timer Save", 
        "Clean Medias", "Pv Mute", "Filter Pv"
    ],
    "Users": [
        "User Info", "Get Profiles", "Get Stories", "Copy Profile"
    ],
    "Games": [
        "Doz", "4inARow",
    ],
    "Variebels": list(VARIEBELS.keys()),
}

def search_category(plugin):
    for category in CATEGORYS:
        if plugin in CATEGORYS[category]:
            return category
    if plugin in client.HELP:
        return client.HELP[plugin]["Category"]
    return None

def gethelp(plugin):
    info = client.HELP[plugin]
    text = f"🔌 {plugin}\n"
    category = search_category(plugin)
    text += f"📂 {category}\n"
    text += f"ℹ️ {info['Help']}\n\n"
    for i, command in enumerate(info["Commands"]):
        cname = command.replace("{CMD}", client.CMD)
        ccname = cname.split(" ")[0]
        scname = "`" + cname.replace(" ", "` `") + "`"
        share = f"http://t.me/share/text?text={ccname}"
        text += f"➡️ {scname}\n"
        if info["Commands"][command]:
            hcom = info["Commands"][command]
            if "Help" in hcom:
                text += f"  ℹ️ {hcom['Help']}\n"
            if "Input" in hcom:
                for inp in hcom["Input"]:
                    inpinf = hcom["Input"][inp]
                    text += f"  ✏️ `{inp}`: {inpinf}\n"
            if "Getid" in hcom:
                text += f"  🆔 {hcom['Getid']}\n"
            if "Reply" in hcom:
                replyes = ", ".join([f"`{reply}`" for reply in hcom["Reply"]])
                text += f"  ↩️ {replyes}\n"
            if "Vars" in hcom:
                variebels = ", ".join([f"`{var}`" for var in hcom["Vars"]])
                text += f"  📍 {variebels}\n"
            if "Note" in hcom:
                text += f"  📝 {hcom['Note']}\n"
        if len(info["Commands"]) != (i + 1):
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
            search = re.search(query, com)
            if search:
                return plugin
    return None

@client.Command(command="Help ?(.*)?")
async def help(event):
    await event.edit("⏳ Loading...")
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

@client.Inline(pattern="Help")
async def inlinehelp(event):
    text = client.getstrings(STRINGS)["main"].format(client.functions.mention(event.client.user.me))
    buttons = []
    category_emojis = {
        "Setting": "⚙️", "Manage": "📊", "Tools": "🛠", "Practical": "🔧",
        "Usage": "📱", "Convert": "🔄", "Funs": "🎉", "Account": "👤",
        "Groups": "👥", "Pv": "💬", "Users": "🙋", "Games": "🎮", "Variebels": "📋"
    }
    for category in CATEGORYS:
        emoji = category_emojis.get(category, "📂")
        buttons.append(Button.inline(f"{emoji} {category}", data=f"GetCategory:{category}"))
    buttons = client.functions.chunker(buttons, [1])  # Single-column layout
    buttons.append([Button.inline("🏠 Home", data="Help"), Button.inline("❌ Close", data="CloseHelp")])
    await event.answer([event.builder.article("Help", text=text, buttons=buttons)])

@client.Callback(data="Help")
async def callhelp(event):
    text = client.getstrings(STRINGS)["main"].format(client.functions.mention(event.client.user.me))
    buttons = []
    category_emojis = {
        "Setting": "⚙️", "Manage": "📊", "Tools": "🛠", "Practical": "🔧",
        "Usage": "📱", "Convert": "🔄", "Funs": "🎉", "Account": "👤",
        "Groups": "👥", "Pv": "💬", "Users": "🙋", "Games": "🎮", "Variebels": "📋"
    }
    for category in CATEGORYS:
        emoji = category_emojis.get(category, "📂")
        buttons.append(Button.inline(f"{emoji} {category}", data=f"GetCategory:{category}"))
    buttons = client.functions.chunker(buttons, [1])  # Single-column layout
    buttons.append([Button.inline("🏠 Home", data="Help"), Button.inline("❌ Close", data="CloseHelp")])
    await event.edit(text=text, buttons=buttons)

@client.Callback(data="GetCategory\\:(.*)")
async def getcategory(event):
    category = str(event.data_match.group(1).decode('utf-8'))
    buttons = []
    if not CATEGORYS[category]:
        return await event.answer(client.getstrings(STRINGS)["notplug"], alert=True)
    for plugin in CATEGORYS[category]:
        buttons.append(Button.inline(plugin, data=f"GetHelp:{plugin}:{category}"))
    buttons = client.functions.chunker(buttons, [3])  # Three-column layout for plugins
    buttons.append([Button.inline("⬅️ Back", data="Help"), Button.inline("🏠 Home", data="Help"), Button.inline("❌ Close", data="CloseHelp")])
    text = client.getstrings(STRINGS)["category"].format(category)
    await event.edit(text=text, buttons=buttons)

@client.Callback(data="GetHelp\\:(.*)\\:(.*)")
async def getplugin(event):
    plugin = event.data_match.group(1).decode('utf-8')
    category = event.data_match.group(2).decode('utf-8')
    text = gethelp(plugin)
    buttons = [[Button.inline("⬅️ Back", data=f"GetCategory:{category}"), Button.inline("🏠 Home", data="Help"), Button.inline("❌ Close", data="CloseHelp")]]
    await event.edit(text=text, buttons=buttons)
    
@client.Callback(data="CloseHelp")
async def closehelp(event):
    text = client.getstrings(STRINGS)["closehelp"]
    await event.edit(text=text)