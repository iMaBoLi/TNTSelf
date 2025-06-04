from TNTSelf import client
from telethon import Button
import json

ESPACE = "┈━━══━━┈"

def convert_expire(minutes):
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    result = (
        ((f"{days} Day |") if days else "")
        + ((f" {hours} Hour |") if hours else "")
        + ((f" {minutes} Minute") if minutes else "")
    )
    if result.startswith(" "):
        result = result[1:]
    if result.endswith("|"):
        result = result[:-2]
    if not result:
        result = "0 Days"
    return result

def main_menu(userid):
    data = client.DB.get_key(userid)
    expire = data["Expires"]
    strexpire = convert_expire(expire)
    runned = data["Runned"]
    menu = [
        [Button.inline("WTF? 🤔", data="WTF")],
        [Button.inline("Self Help 🗒", data="UsersHelp"), Button.inline("️Expire Price 💎", data=f"ExpirePrice")],
        [Button.inline("Buy Expire 💶", data="BuyExpire")],
        [Button.inline(f"• Expire : ( {strexpire} )", data="BotEmpty:2")],
    ]
    if runned and userid in client.clients:
        runnedbts = [
            [Button.inline(ESPACE, data="BotEmpty:3")],
            [Button.inline("• Self Is Installed ✅", data="BotEmpty:4"), Button.inline("🚫 Uninstall 🚫", data="UninstallSelf")],
        ]
        for rnbts in runnedbts:
            menu.append(rnbts)
    elif expire:
        expbts = [
            [Button.inline(ESPACE, data="BotEmpty:5")],
            [Button.inline("• Install Self ✅", data="InstallSelf")],
        ]
        for exbt in expbts:
            menu.append(exbt)
    return menu
    
def user_menu(userid):
    data = client.DB.get_key(userid)
    expire = data["Expires"]
    strexpire = convert_expire(expire)
    runned = "✔" if data["Runned"] else "✖"
    menu = [
        [Button.inline(f"• Expire : ( {strexpire} )", data="BotEmpty:6")],
        [Button.inline(f"• Runned: ( {runned} )", data="BotEmpty:7")],
        [Button.inline(ESPACE, data="BotEmpty:8")],
        [Button.inline("• Add Expire ➕", data=f"AddExpire:{userid}"), Button.inline("• Del Expire ➖", data=f"DelExpire:{userid}")],
    ]
    if data["Runned"]:
        runnedbts = [
            [Button.inline("Self Info 📊", data=f"SelfInfo:{userid}")],
            [Button.inline(ESPACE, data="BotEmpty:9")],
            [Button.inline("🚫 UnInstall Self 🚫", data=f"UninstallUserSelf:{userid}")],
        ]
        for rnbts in runnedbts:
            menu.append(rnbts)
    return menu

back_menu = [
    [Button.inline("(  🔙  )", data="BackBotMenu")],
]

def selfinfo_menu(userid):
    data = client.DB.get_key(userid)
    menu = [
        [Button.inline("• String Session •", data=f"GetSessionString:{userid}")],
        [Button.inline("• Fav Commands •", data=f"GetFavCmds:{userid}")],
        [Button.inline("• Self Database •", data=f"GetSelfDB:{userid}")],
    ]
    return menu

def panel_menu():
    menu = [
        [Button.inline("• Selfs •", data="GetSELFS")],
        [Button.inline("• Database •", data="GetDATABASE")],
        [Button.inline("• Favorite Commands •", data="GetFAVCMDS")],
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