from TNTSelf import client
from telethon import Button

ESPACE = "⊱┈───╌╌───┈⊰"
ESPACE2 = "┈━━══━━┈"

def main_menu(userid):
    data = client.DB.get_key(userid)
    coins = data["Coins"]
    invites = data["Invites"]
    runned = data["Runned"]
    menu = [
        [Button.inline("WTF? 🤔", data="WTF")],
        [Button.inline("Self Help 🗒", data="UsersHelp"), Button.inline("️Coin Price 💎", data=f"CoinPrice")],
        [Button.inline("Buy Coin 💶", data="BuyCoin")],
        [Button.inline(ESPACE, data="Empty")],
        [Button.inline(f"🪙 Coins: ( {coins} )", data="Empty")],
        [Button.inline(ESPACE, data="Empty")],
        [Button.inline("• Invites :", data="Empty"), Button.inline(f"( {invites} )", data="Empty")],
    ]
    if runned and userid in client.clients:
        runnedbts = [
            [Button.inline(ESPACE2, data="Empty")],
            [Button.inline("• Self Is Installed ✅", data="Empty"), Button.inline("🚫 Uninstall 🚫", data="UninstallSelf")],
        ]
        for rnbts in runnedbts:
            menu.append(rnbts)
    elif coins:
        expbts = [
            [Button.inline(ESPACE2, data="Empty")],
            [Button.inline("• Install Self ✅", data="InstallSelf")],
        ]
        for exbt in expbts:
            menu.append(exbt)
    return menu
    
def user_menu(userid):
    data = client.DB.get_key(userid)
    coins = data["Coins"]
    invites = data["Invites"]
    runned = "✔" if data["Runned"] else "✖"
    menu = [
        [Button.inline(f"🪙 Coins: ( {coins} )", data="Empty")],
        [Button.inline(f"• Invites: ( {invites} )", data="Empty")],
        [Button.inline(f"• Runned: ( {runned} )", data="Empty")],
        [Button.inline(ESPACE, data="Empty")],
        [Button.inline("• Add Coin •", data=f"AddCoin:{userid}"), Button.inline("• Del Coin •", data=f"DelCoin:{userid}")],
    ]
    if data["Runned"]:
        runnedbts = [
            [Button.inline(ESPACE2, data="Empty")],
            [Button.inline("🚫 Uninstall 🚫", data=f"UninstallUserSelf:{userid}")],
        ]
        for rnbts in runnedbts:
            menu.append(rnbts)
    return menu

back_menu = [
    [Button.inline("( 🔙 )", data="BackBotMenu")],
]

@client.Callback(data="Empty", onlysubs=False)
async def empty(event):
    await event.answer(client.STRINGS["inline"]["Show"], alert=True)