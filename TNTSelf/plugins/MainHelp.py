from TNTSelf import client
from telethon import types, Button
from .Variebels import VARIEBELS
import re

__NAME__ = "Help"
__INFO__ = {
    "Help": "To Get Help About Self Commands!",
    "Commands": {
        "{CMD}Help": {"Help": "To Get Help Panel"},
        "{CMD}Help <Name>": {
            "Help": "To Get Help Of Plugin",
            "Input": {"<Name>": "Name Of Plugin"},
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

# --- Configuration & Strings ---
STRINGS = {
    "notfound": "**✾ The Plugin With Name** ( `{}` ) **Is Not Available!**",
    "notplug": "✾ No plugins found in this category!",
    "main": "**ᯓ Dear** ( {} )\n   **✾ Welcome To TNT Self Help!**\n      **✾ Please Select A Category:**",
    "category": "**ᯓ Dear** ( {} )\n   **✾ Exploring** ( `{}` ) **Category**\n      **✾ Choose a plugin to see details:**",
    "closehelp": "**☻ The Help Panel Successfully Closed!**",
}

# Categories structure: Category Name -> List of Plugin Groups
CATEGORY_DATA = {
    "Setting": [["Help", "Panel"], ["Self", "Bot"], ["Ping"], ["Lists", "Manage"], ["Realm", "BackUp"], ["Save", "Similar", "Privacy"]],
    "Manage": [["Quick"], ["Spector"], ["Calculator"], ["White", "Black"], ["MarkRead"], ["Monshi", "Monshi Pv", "Offline Monshi"], ["Enemy", "Foshs"], ["Auto", "Love", "Echo"], ["Timer", "Until"]],
    "Tools": [["Unzip", "Translate", "Time"], ["Gemini", "Shazam"], ["Currency Price", "Crypto Price"], ["Gold Price", "Coin Price"], ["PDF To Image", "QrCode", "Upload Site"], ["SpeechText", "RemoveBg", "Ocr"], ["Logo"], ["Image Slicer", "Screen Shot"], ["Ai Image"], ["Weather", "Country Info"], ["Digikala"], ["Pinterest", "Unsplash", "Pixabay"]],
    "Practical": [["Action", "Copy Action"], ["Edit Modes"], ["Anti Forward", "Anti Edit", "Auto Edit"], ["Smart Edit"], ["Auto Delete", "Auto Translate"], ["Get Content"], ["Reaction", "Repeat", "Replace"], ["Emoji", "Poker"]],
    "Usage": [["Youtube", "Instagram", "Github"], ["Aparat", "iMDb"], ["SoundCloud", "Spotify"], ["Google Search", "Google Play"], ["Football", "News"], ["Trim Video", "Trim Audio", "Video Shot"], ["Extract Audio"], ["Edit Duration", "Music Info"], ["Tron Checker", "Rotater", "Convert Date"], ["Cover File"]],
    "Convert": [["Convert Video", "Convert Photo"], ["Filter Photo", "Filter Video"], ["Collage Photo", "Combine Photo"], ["ReSize Photo"], ["Bw Photo", "Invert Photo", "Color Photo"], ["Flip Photo", "Round Photo", "Swirl Photo"], ["Instagram Filter"]],
    "Funs": [["Bank Card", "Wikipedia"], ["Poem"], ["FakeMail", "Password"], ["Number To Word"], ["Sign", "Copy Sticker"], ["Len", "Contact", "Emojis"], ["Fake Contact"]],
    "Account": [["My Info", "Share Me"], ["Edit Profile", "Set Profile"], ["Random Music"], ["Clean Blocks"], ["Name Time", "Bio Time"], ["My Stickers"], ["Left", "Chats Count"], ["Del Profiles", "Clean Profiles"], ["Add Contacts", "Del Contacts"], ["Clean Gifs", "Clean Stickers"], ["Global Search", "Online"]],
    "Groups": [["Chat Info"], ["Ban", "Kick", "Mute"], ["Get Joins", "Get Lefts"], ["Get Users"], ["Chat Stories", "Invite VC"], ["Stats", "Search"], ["Delete Msg", "Clean Between"], ["Welcome", "GoodBy", "Comment"], ["Slow Mode"], ["Auto Join", "Auto Leave"], ["Channel Sign"]],
    "Pv": [["MutePv", "LockPv"], ["Anti Spam"], ["Media Save", "Timer Save"], ["Clean Medias"], ["Filter Pv"], ["Pv Mute"]],
    "Users": [["User Info"], ["Get Profiles", "Get Stories"], ["Copy Profile"]],
    "Games": [["Doz"], ["4inARow"], ["Chess"]],
}

# Dynamic category for Variable
CATEGORY_DATA["Variebels"] = list(client.functions.chunks(list(VARIEBELS.keys()), 2))

EMOJIS = {
    "Setting": "⚙️", "Manage": "📊", "Tools": "🛠", "Practical": "🔧",
    "Usage": "📱", "Convert": "🔄", "Funs": "🎉", "Account": "👤",
    "Groups": "👥", "Pv": "💬", "Users": "🙋", "Games": "🎮", "Variebels": "📋"
}

# --- Helper Functions ---

def get_category_by_plugin(plugin):
    for category, groups in CATEGORY_DATA.items():
        for group in groups:
            if plugin in group:
                return category
    return None

def generate_help_text(plugin):
    info = client.HELP[plugin]
    category = get_category_by_plugin(plugin) or "General"
    
    lines = [
        f"%%**࿇ Plugin:** ( `{plugin}` )%%",
        f"%%**࿇ Category:** ( `{category}` )%%",
        f'%%**࿇ Help:** ( `{info["Help"]}` )%%',
        "\n⊱┈───╌ ❈ ╌───┈⊰"
    ]

    for i, cmd_key in enumerate(info["Commands"]):
        cname = cmd_key.replace("{CMD}", client.CMD)
        ccname = cname.split(" ")[0]
        scname = f"`{cname.replace(' ', ' ` `')}`"
        share = f"http://t.me/share/text?text={ccname}"
        
        lines.append(f"\n[➜]({share}) : {scname}")
        
        cmd_details = info["Commands"][cmd_key]
        if isinstance(cmd_details, dict):
            lines.append("")
            if "Help" in cmd_details:
                lines.append(f"    **💡 Help:** `{cmd_details['Help']}`")
            if "Input" in cmd_details:
                for inp, inf in cmd_details["Input"].items():
                    lines.append(f"    **✏️** `{inp}` : __{inf}__")
            if "Getid" in cmd_details:
                lines.append(f"    **🆔 GetID:** __{cmd_details['Getid']}__")
            if "Reply" in cmd_details:
                replies = " - ".join([f"__{r}__" for r in cmd_details["Reply"]])
                lines.append(f"    **↩️ Reply:** {replies}")
            if "Vars" in cmd_details:
                vars_str = "\n          ".join([f"`{v}`" for v in cmd_details["Vars"]])
                lines.append(f"    **📍 Variebels:** {vars_str}")
            if "Note" in cmd_details:
                lines.append(f"    **📝 Note:** __{cmd_details['Note']}__")

        if i < len(info["Commands"]) - 1:
            lines.append("\n┈━━═ ☆ ═━━┈")
            
    return "\n".join(lines)

def find_plugin_by_query(query):
    query = query.split(" ")[0].lower().replace(" ", "")
    for plugin in client.HELP:
        if query == plugin.replace(" ", "").lower():
            return plugin
        for com in client.HELP[plugin]["Commands"]:
            if query in com.split(" ")[0].lower():
                return plugin
    return None

# --- Handlers ---

@client.Command(command="Help ?(.*)?")
async def help_cmd(event):
    await event.edit(client.STRINGS["wait"])
    pname = event.pattern_match.group(1)
    if pname:
        plugin = find_plugin_by_query(pname)
        if not plugin:
            return await event.edit(client.getstrings(STRINGS)["notfound"].format(pname))
        await event.edit(generate_help_text(plugin))
    else:
        res = await event.client.inline_query(client.bot.me.username, "Help")
        if res:
            await res[0].click(event.chat_id)
        await event.delete()

@client.Inline(pattern="Help")
async def inlinehelp(event):
    text = client.getstrings(STRINGS)["main"].format(client.functions.mention(event.client.user.me))
    buttons = []
    for category, groups in CATEGORY_DATA.items():
        count = sum(len(group) for group in groups)
        btn_text = f"{EMOJIS[category]} {category} ({count})"
        buttons.append(Button.inline(btn_text, data=f"GetCategory:{category}", color="blue"))
    
    # Chunking buttons to fit Telegram limits
    buttons = client.functions.chunker(buttons, [2, 1])
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")])
    await event.answer([event.builder.article("TNTSelf - Help", text=text, buttons=buttons)])

@client.Callback(data=r"Help")
async def callhelp(event):
    text = client.getstrings(STRINGS)["main"].format(client.functions.mention(event.client.user.me))
    buttons = []
    for category, groups in CATEGORY_DATA.items():
        count = sum(len(group) for group in groups)
        btn_text = f"{EMOJIS[category]} {category} ({count})"
        buttons.append(Button.inline(btn_text, data=f"GetCategory:{category}", color="blue"))
    
    buttons = client.functions.chunker(buttons, [2, 1])
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")])
    await event.edit(text=text, buttons=buttons)

@client.Callback(data=r"GetCategory\:(.*)")
async def getcategory(event):
    category = event.data_match.group(1).decode('utf-8')
    if category not in CATEGORY_DATA:
        return await event.answer(client.getstrings(STRINGS)["notplug"], alert=True)
        
    buttons = []
    for group in CATEGORY_DATA[category]:
        row = [Button.inline(f"• {p} •", data=f"GetHelp:{p}:{category}", color="blue") for p in group]
        buttons.append(row)
        
    buttons.append([
        Button.inline(client.STRINGS["inline"]["Back"], data="Help", color="green"), 
        Button.inline(client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")
    ])
    await event.edit(text=client.getstrings(STRINGS)["category"].format(event.client.user.me, category), buttons=buttons)

@client.Callback(data=r"GetHelp\:(.*)\:(.*)")
async def gethelp_detail(event):
    plugin = event.data_match.group(1).decode('utf-8')
    category = event.data_match.group(2).decode('utf-8')
    
    if plugin not in client.HELP:
        return await event.answer(client.getstrings(STRINGS)["notfound"].format(plugin), alert=True)

    # Generate the help text for the selected plugin
    help_text = generate_help_text(plugin)
    
    # Create back buttons
    buttons = [
        [Button.inline(client.getstrings(STRINGS)["inline"]["Back"], data="GetCategory:" + category, color="green")],
        [Button.inline(client.getstrings(STRINGS)["inline"]["Close"], data="CloseHelp", color="red")]
    ]
    
    await event.edit(text=help_text, buttons=buttons)

@client.Callback(data="CloseHelp")
async def close_help(event):
    await event.message.delete()