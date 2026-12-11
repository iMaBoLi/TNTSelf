from telethon import Button
from TNTSelf import client
from TNTSelf.plugins.MainHelp import (
    CATEGORYS, CEMOJIS, gethelp, main_menu_text, main_menu_buttons,
    category_buttons, search_category,
)
from .Menus import back_menu


def usersgethelp(plugin):
    return gethelp(plugin)


@client.Callback(data="UsersHelp", onlysubs=False)
async def userscallhelp(event):
    user = await event.get_sender()
    text = main_menu_text().format(client.functions.mention(user))
    await event.edit(text=text, buttons=main_menu_buttons())


@client.Callback(data=r"UsersGetCategory:(.+)", onlysubs=False)
async def usersgetcategory(event):
    category = event.data_match.group(1).decode("utf-8")
    if category not in CATEGORYS:
        return await event.answer("دسته‌بندی پیدا نشد.", alert=True)
    buttons, page, total_pages = category_buttons(category, 1)
    text = f"{CEMOJIS.get(category, '📁')} **{category}**\n\nصفحه {page} از {total_pages}"
    await event.edit(text=text, buttons=buttons)


@client.Callback(data=r"UsersGetHelp:([^:]+):(.+)", onlysubs=False)
async def usersplugin(event):
    plugin = event.data_match.group(1).decode("utf-8")
    category = event.data_match.group(2).decode("utf-8")
    if plugin not in client.HELP:
        return await event.answer("راهنمای این افزونه در دسترس نیست.", alert=True)
    buttons = [[
        Button.inline("↩️ بازگشت", data=f"UsersGetCategory:{category}"),
        Button.inline("🏠 خانه", data="UsersHelp"),
    ]]
    await event.edit(text=usersgethelp(plugin), buttons=buttons)
