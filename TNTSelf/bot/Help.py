from telethon import Button
from TNTSelf import client
from TNTSelf.plugins.MainHelp import CATEGORYS, CEMOJIS, gethelp, main_menu_text
from .Menus import back_menu


def usersgethelp(plugin):
    return gethelp(plugin)


@client.Callback(data="UsersHelp", onlysubs=False)
async def userscallhelp(event):
    user = await event.get_sender()
    text = main_menu_text().format(client.functions.mention(user))
    buttons = []
    for category in CATEGORYS:
        count = sum(len(row) for row in CATEGORYS[category])
        label = f"{CEMOJIS.get(category, '📁')} {category} ({count})"
        buttons.append(Button.inline(label, data=f"UsersGetCategory:{category}"))
    rows = client.functions.chunker(buttons, [2, 1])
    rows.append([Button.inline("↩️ Back", data="BackBotMenu")])
    await event.edit(text=text, buttons=rows)


@client.Callback(data=r"UsersGetCategory:(.+)", onlysubs=False)
async def usersgetcategory(event):
    category = event.data_match.group(1).decode("utf-8")
    if category not in CATEGORYS:
        return await event.answer("Category not found.", alert=True)
    buttons = []
    for row in CATEGORYS[category]:
        row_buttons = []
        for plugin in row:
            if plugin in client.HELP:
                row_buttons.append(Button.inline(
                    f"• {plugin} •",
                    data=f"UsersGetHelp:{plugin}:{category}",
                ))
        if row_buttons:
            buttons.append(row_buttons)
    buttons.append([Button.inline("↩️ Back", data="UsersHelp")])
    await event.edit(
        text=f"{CEMOJIS.get(category, '📁')} **{category}**\n\nSelect a plugin:",
        buttons=buttons,
    )


@client.Callback(data=r"UsersGetHelp:([^:]+):(.+)", onlysubs=False)
async def usersplugin(event):
    plugin = event.data_match.group(1).decode("utf-8")
    category = event.data_match.group(2).decode("utf-8")
    if plugin not in client.HELP:
        return await event.answer("Help for this plugin is currently unavailable.", alert=True)
    buttons = [[
        Button.inline("↩️ Back", data=f"UsersGetCategory:{category}"),
        Button.inline("🏠 Home", data="UsersHelp"),
    ]]
    await event.edit(text=usersgethelp(plugin), buttons=buttons)
