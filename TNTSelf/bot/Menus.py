from TNTSelf import client
from telethon import Button

ESPACE = "⊱┈───╌ ❈ ╌───┈⊰"

def main_menu(userid):
    data = client.DB.get_key(userid)
    expire = 0
    if data:
        expire = data["Expire"]
    menu = [
        [Button.inline("WTF? 🤔", data="WTF")],
        [Button.inline("Self Help 🗒", data="UsersHelp"), Button.inline("️Self Price 💎", data="SelfPrice")],
        [Button.inline("Auth Self 💡", data="AuthSelf"), Button.inline("Buy Self 💶", data="BuySelf")],
        [Button.inline(ESPACE, data="Empty")],
        [Button.inline("• Expire :", data="Empty"), Button.inline(f"( {expire} Days )", data="Empty")],
    ]
    return menu

back_menu = [
    [Button.inline("( 🔙 )", data="BackBotMenu")],
]

@client.Callback(data="Empty")
async def empty(event):
    await event.answer(client.STRINGS["inline"]["Show"], alert=True)