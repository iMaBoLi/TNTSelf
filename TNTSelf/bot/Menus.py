from TNTSelf import client
from telethon import Button
import json

ESPACE = "┈━━══━━┈"

def convert_expire(minutes):
    days, minutes = divmod(minutes, 1440)
    hours, minutes = divmod(minutes, 60)
    parts = []
    if days: parts.append(f"{days} Day")
    if hours: parts.append(f"{hours} Hour")
    if minutes: parts.append(f"{minutes} Minute")
    return " | ".join(parts) if parts else "0 Days"

def main_menu(userid):
    data = client.DB.get_key(userid)
    expire = data["Expires"]
    strexpire = convert_expire(expire)
    runned = data["Runned"]
    menu = [
        [Button.inline("🤨 WTF?!", data="WTF", color="blue")],
        [Button.inline("📘 Self Help", data="UsersHelp", color="blue"), Button.inline("💎 Expire Pricing", data="ExpirePrice", color="blue")],
        [Button.inline("🛒 Purchase Expire", data="BuyExpire", color="green")],
        [Button.inline(f"🕒 Expire: ( {strexpire} )", data="BotEmpty:2", color="blue")],
    ]
    if runned and userid in client.clients:
        runnedbts = [
            [Button.inline(ESPACE, data="BotEmpty:3")],
            [Button.inline("✅ Self is Active", data="BotEmpty:4", color="green"), Button.inline("❌ Uninstall Self", data="UninstallSelf", color="red")],
        ]
        for rnbts in runnedbts:
            menu.append(rnbts)
    elif expire:
        expbts = [
            [Button.inline(ESPACE, data="BotEmpty:5")],
            [Button.inline("📦 Install Self", data="InstallSelf", color="green")],
        ]
        for exbt in expbts:
            menu.append(exbt)
    return menu

def user_menu(userid):
    data = client.DB.get_key(userid)
    expire = data["Expires"]
    strexpire = convert_expire(expire)
    runned = "✔️" if data["Runned"] else "✖️"
    rcolor = "green" if data["Runned"] else "red"
    menu = [
        [Button.inline(f"🕒 Expire: ( {strexpire} )", data="BotEmpty:6", color="blue")],
        [Button.inline(f"⚙️ Running: ( {runned} )", data="BotEmpty:7", color=rcolor)],
        [Button.inline(ESPACE, data="BotEmpty:8")],
        [Button.inline("➕ Add Expire", data=f"AddExpire:{userid}"), Button.inline("➖ Remove Expire", data=f"DelExpire:{userid}")],
    ]
    if data["Runned"]:
        runnedbts = [
            [Button.inline("📊 Self Info", data=f"SelfInfo:{userid}")],
            [Button.inline(ESPACE, data="BotEmpty:9")],
            [Button.inline("🚫 Uninstall Self", data=f"UninstallUserSelf:{userid}", color="red")],
        ]
        for rnbts in runnedbts:
            menu.append(rnbts)
    return menu

back_menu = [
    [Button.inline("( 🔙 Back )", data="BackBotMenu", color="red")],
]

def selfinfo_menu(userid):
    menu = [
        [Button.inline("🔐 Session String", data=f"GetSessionString:{userid}")],
        [Button.inline("🔐 Bot Session", data=f"GetBotSessionString:{userid}")],
        [Button.inline("⭐ Favorite Commands", data=f"GetFavCmds:{userid}")],
        [Button.inline("🗂 Self Database", data=f"GetSelfDB:{userid}")],
    ]
    return menu

def panel_menu():
    menu = [
        [Button.inline("👤 All Selfs", data="GetSELFS")],
        [Button.inline("🧩 Full Database", data="GetDATABASE")],
        [Button.inline("⭐ Favorites Commands", data="GetFAVCMDS")],
    ]
    return menu
    
def setting_menu(userid):
    menu = [
        [Button.inline("🌐 Region", data=f"SetRegion:{userid}")],
    ]
    return menu

@client.Callback(data=r"BotEmpty:(.*)", onlysubs=False)
async def empty(event):
    await event.answer(client.STRINGS["inline"]["Show"], alert=True)

def deep_json_parse(data):
    if isinstance(data, dict):
        for key, value in list(data.items()):
            if isinstance(value, str):
                try:
                    parsed_value = json.loads(value)
                    data[key] = deep_json_parse(parsed_value)
                except json.JSONDecodeError:
                    continue
            elif isinstance(value, (dict, list)):
                data[key] = deep_json_parse(value)
    elif isinstance(data, list):
        for i in range(len(data)):
            if isinstance(data[i], str):
                try:
                    parsed_value = json.loads(data[i])
                    data[i] = deep_json_parse(parsed_value)
                except json.JSONDecodeError:
                    continue
            elif isinstance(data[i], (dict, list)):
                data[i] = deep_json_parse(data[i])
    return data