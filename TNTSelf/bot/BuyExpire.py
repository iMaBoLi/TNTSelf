from TNTSelf.compat import Button
from TNTSelf import client
from .Menus import back_menu
from .common import bot_settings, user_data


@client.Callback(data="BuyExpire", onlysubs=False)
async def buyexpire(event):
    admin_id = client.ADMINS[0] if client.ADMINS else None
    text = "**֍ Buy Or Renew Subscription**\n\nContact The Administrator To Purchase Or Renew Your Subscription."
    discount = user_data(event.sender_id).get("Discount")
    if discount:
        text += f"\n\n**֍ Your Discount:** `{discount['percent']}%` ( Code `{discount['code']}` )"
    buttons = []
    support = (bot_settings().get("support") or "").strip().lstrip("@")
    if support:
        buttons.append([Button.url("Contact Support 👤", f"https://t.me/{support}")])
    elif admin_id:
        buttons.append([Button.url("Contact Admin 👤", f"tg://user?id={admin_id}")])
    buttons.extend(back_menu(event.sender_id))
    await event.edit(text, buttons=buttons)
