from TNTSelf import client
from telethon import Button

ESPACE = "⊱┈───╌ ❈ ╌───┈⊰"

def main_menu(userid):
    data = client.DB.get_key(userid)
    expire = data["Expire"]
    coins = data["Coins"]
    invites = data["Invites"]
    menu = [
        [Button.inline("WTF? 🤔", data="WTF")],
        [Button.inline("Self Help 🗒", data="UsersHelp"), Button.inline("️Coin Price 💎", data=f"CoinPrice")],
        [Button.inline("Auth Self 💡", data="AuthSelf"), Button.inline("Buy Self 💶", data="BuySelf")],
        [Button.inline(ESPACE, data="Empty")],
        [Button.inline(f"🪙 [ {coins} ] 🪙", data="Empty")],
        [Button.inline(ESPACE, data="Empty")],
        [Button.inline("• Expire :", data="Empty"), Button.inline(f"( {expire} Days )", data="Empty")],
        [Button.inline("• Invites :", data="Empty"), Button.inline(f"( {invites} )", data="Empty")],
    ]
    return menu

back_menu = [
    [Button.inline("( 🔙 )", data="BackBotMenu")],
]

@client.Callback(data="Empty")
async def empty(event):
    await event.answer(client.STRINGS["inline"]["Show"], alert=True)