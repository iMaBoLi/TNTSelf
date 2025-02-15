from TNTSelf import client
from telethon import Button
from .Menus import back_menu

STRINGS = {
    "buy": "**{STR} Please Contact The Admin For Purchases:**",
}

@client.Callback(data="BuyExpire", onlysubs=False)
async def buyexpire(event):
    text = client.getstrings(STRINGS)["buy"]
    buttons = [
        [Button.url("• Admin 👤", "https://t.me/iTsAboliF")],
        back_menu[0]
    ]
    await event.edit(text, buttons=buttons)