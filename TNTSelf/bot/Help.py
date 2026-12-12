from telethon import Button
from TNTSelf import client
from TNTSelf.plugins.MainHelp import (
    CATEGORYS, CATEGORY_FA, CEMOJIS, gethelp, main_menu_text,
    main_menu_buttons, category_buttons,
)
from TNTSelf.functions.i18n import get_language


def _language(event):
    return get_language("bot", user_id=event.sender_id, global_db=client.DB)


@client.Callback(data="UsersHelp", onlysubs=False)
async def userscallhelp(event):
    language = _language(event)
    user = await event.get_sender()
    text = main_menu_text(language, client.functions.mention(user))
    await event.edit(text=text, buttons=main_menu_buttons(language, category_prefix="UsersGetCategory", close_callback="UsersCloseHelp"))


@client.Callback(data=r"UsersGetCategory:([^:]+)(?::(\d+))?", onlysubs=False)
async def usersgetcategory(event):
    language = _language(event)
    category = event.data_match.group(1).decode("utf-8")
    page = int(event.data_match.group(2).decode("utf-8")) if event.data_match.group(2) else 1
    if category not in CATEGORYS:
        return await event.answer("دسته‌بندی پیدا نشد." if language == "fa" else "Category not found.", alert=True)
    buttons, page, total = category_buttons(category, page, language, prefix="UsersGetHelp")
    label = CATEGORY_FA.get(category, category) if language == "fa" else category
    text = f"📚 **{label}**\n\n📍 {page}/{total}\n\n" + ("یک پلاگین را انتخاب کنید:" if language == "fa" else "Select a plugin:")
    buttons.append([Button.inline("↩️ بازگشت" if language == "fa" else "↩️ Back", data="UsersHelp")])
    await event.edit(text=text, buttons=buttons)


@client.Callback(data=r"UsersGetHelp:([^:]+):(.+)", onlysubs=False)
async def usersplugin(event):
    language = _language(event)
    plugin = event.data_match.group(1).decode("utf-8")
    category = event.data_match.group(2).decode("utf-8")
    if plugin not in client.HELP:
        return await event.answer("راهنمای این پلاگین در دسترس نیست." if language == "fa" else "Plugin help is unavailable.", alert=True)
    buttons = [[
        Button.inline("↩️ بازگشت" if language == "fa" else "↩️ Back", data=f"UsersGetCategory:{category}:1"),
        Button.inline("🏠 خانه" if language == "fa" else "🏠 Home", data="UsersHelp"),
    ]]
    await event.edit(text=gethelp(plugin, language), buttons=buttons)


@client.Callback(data="UsersHelpEmpty", onlysubs=False)
async def help_empty(event):
    await event.answer()


@client.Callback(data="UsersCloseHelp", onlysubs=False)
async def usersclosehelp(event):
    language = _language(event)
    await event.edit(
        "👋 **مرکز راهنما بسته شد؛ هر زمان خواستی برگرد!**"
        if language == "fa" else "👋 **Help Center closed — see you soon!**"
    )
