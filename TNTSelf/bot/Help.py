from telethon import Button
from TNTSelf import client
from TNTSelf.plugins.MainHelp import (
    CATEGORY_ICONS, STRINGS as HELP_STRINGS, _category_data, _category_label,
    _paginate, _plugin_count, _command_count, _plugin_page,
)

STRINGS = {
    "home": "📚 **TNT SELF · HELP CENTER**\n\n👤 {mention}\n\n📦 **{plugins}** plugins · 🗂 **{categories}** categories · ⌨️ **{commands}** commands\n\n✨ Choose a category to explore its plugins.",
    "category": "📚 **{label}**\n\n📍 {page}/{total}\n\nSelect a plugin:",
    "no_category": "Category not found.",
    "no_plugin": "Plugin help is unavailable.",
    "closed": "👋 **Help Center closed — see you soon!**",
    "back": "↩️ Back",
    "home_button": "🏠 Home",
}


def _home_buttons(categories):
    buttons = [
        Button.inline(f"{CATEGORY_ICONS.get(name, '📁')} {_category_label(name)} · {len(plugins)}",
                      data=f"UsersGetCategory:{name}:1")
        for name, plugins in categories.items()
    ]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    rows.append([Button.inline(HELP_STRINGS["close"], data="UsersCloseHelp")])
    return rows


@client.Callback(data="UsersHelp", onlysubs=False)
async def userscallhelp(event):
    user = await event.get_sender()
    categories = _category_data()
    text = STRINGS["home"].format(
        mention=client.functions.mention(user),
        plugins=_plugin_count(categories),
        categories=len(categories),
        commands=_command_count(),
    )
    await event.edit(text=text, buttons=_home_buttons(categories))


@client.Callback(data=r"UsersGetCategory:([^:]+)(?::(\d+))?", onlysubs=False)
async def usersgetcategory(event):
    category = event.data_match.group(1).decode("utf-8")
    page = int(event.data_match.group(2).decode("utf-8")) if event.data_match.group(2) else 1
    categories = _category_data()
    if category not in categories:
        return await event.answer(STRINGS["no_category"], alert=True)
    plugins, page, total = _paginate(categories[category], page)
    buttons = [
        [Button.inline(f"• {name} •", data=f"UsersGetHelp:{name}:{category}") for name in plugins[i:i + 2]]
        for i in range(0, len(plugins), 2)
    ]
    nav = []
    if page > 1:
        nav.append(Button.inline(HELP_STRINGS["previous"], data=f"UsersGetCategory:{category}:{page - 1}"))
    if page < total:
        nav.append(Button.inline(HELP_STRINGS["next"], data=f"UsersGetCategory:{category}:{page + 1}"))
    if nav:
        buttons.append(nav)
    buttons.append([Button.inline(STRINGS["back"], data="UsersHelp")])
    text = STRINGS["category"].format(label=_category_label(category), page=page, total=total)
    await event.edit(text=text, buttons=buttons)


@client.Callback(data=r"UsersGetHelp:([^:]+):(.+)", onlysubs=False)
async def usersplugin(event):
    plugin = event.data_match.group(1).decode("utf-8")
    category = event.data_match.group(2).decode("utf-8")
    if plugin not in client.HELP:
        return await event.answer(STRINGS["no_plugin"], alert=True)
    text = _plugin_page(plugin, _category_data(), 1)[0]
    buttons = [[
        Button.inline(STRINGS["back"], data=f"UsersGetCategory:{category}:1"),
        Button.inline(STRINGS["home_button"], data="UsersHelp"),
    ]]
    await event.edit(text=text, buttons=buttons)


@client.Callback(data="UsersHelpEmpty", onlysubs=False)
async def help_empty(event):
    await event.answer()


@client.Callback(data="UsersCloseHelp", onlysubs=False)
async def usersclosehelp(event):
    await event.edit(STRINGS["closed"])
