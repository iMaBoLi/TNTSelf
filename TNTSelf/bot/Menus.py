from TNTSelf import client
from telethon import Button

def main_menu(userid):
    data = client.DB.get_key(userid)
    expire = 0
    if data:
        expire = data["Expire"]
    menu = [
        [Button.Inline("WTF? 🤔", data="WTF")],
        [Button.Inline("Self Help 🗒", data="UsersHelp"), Button.Inline("️Self Price 💎", data="SelfPrice")],
        [Button.Inline("Auth Self ✔️", data="AuthSelf"), Button.Inline("Buy Slef 💶", data="BuySelf")],
        [Button.Inline("• Expire :", data="Empty"), Button.Inline(f"( {expire} Days )", data="Empty")],
    ]
    return menu

back_menu = [
    [Button.Inline("( 🔙 )", data="BackBotMenu")],
]

@client.Callback(data="Empty")
async def empty(event):
    await event.answer(client.STRINGS["inline"]["Show"], alert=True)