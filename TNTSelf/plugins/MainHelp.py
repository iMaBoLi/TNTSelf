from __future__ import annotations

import math
import re
from difflib import get_close_matches
from telethon import Button
from TNTSelf import client
from .Variebels import VARIEBELS
from TNTSelf.functions.i18n import get_language, plugin_text

__NAME__ = "Help"
__INFO__ = {
    "Help": "Browse every installed plugin, search commands and open detailed usage guides.",
    "Help_fa": "مرور همه پلاگین‌های نصب‌شده، جستجوی دستورها و مشاهده راهنمای کامل استفاده.",
    "Commands": {
        "{CMD}Help": {"Help": "Open the interactive Help Center.", "Help_fa": "باز کردن مرکز راهنمای تعاملی."},
        "{CMD}Help <Name>": {"Help": "Show commands and usage for a plugin.", "Help_fa": "نمایش دستورها و روش استفاده از یک پلاگین."},
        "{CMD}Help search <Query>": {"Help": "Search installed plugins and their commands.", "Help_fa": "جستجو میان پلاگین‌های نصب‌شده و دستورهای آن‌ها."},
        "{CMD}Help categories": {"Help": "List Help Center categories.", "Help_fa": "نمایش دسته‌بندی‌های مرکز راهنما."},
    },
}
client.HELP.update({__NAME__: __INFO__})

CATEGORY_SEEDS = {
    "Setting": ["Help", "Panel", "Self", "Bot", "Ping", "Info", "Usage", "Lists", "Manage", "Realm", "BackUp", "Save", "Similar", "Privacy", "Health", "Main Manage"],
    "Manage": ["Quick", "Spector", "Calculator", "White", "Black", "MarkRead", "Monshi", "Monshi Pv", "Offline Monshi", "Enemy", "Foshs", "Auto", "Love", "Echo", "Timer", "Until"],
    "Tools": ["Text Studio", "File Digest", "Link Preview", "Unzip", "Translate", "Time", "Gemini", "Shazam", "Currency Price", "Crypto Price", "Gold Price", "Coin Price", "PDF To Image", "QrCode", "Upload Site", "UrlUpload", "SpeechText", "RemoveBg", "Ocr", "Logo", "Image Slicer", "Screen Shot", "Ai Image", "Weather", "Country Info", "Digikala", "Pinterest", "Unsplash", "Pixabay", "Calculator"],
    "Practical": ["Action", "Copy Action", "Edit Modes", "Anti Forward", "Anti Edit", "Auto Edit", "Smart Edit", "Auto Delete", "Auto Translate", "Get Content", "Reaction", "Repeat", "Replace", "Emoji", "Poker"],
    "Usage": ["Youtube", "Instagram", "Github", "Aparat", "iMDb", "SoundCloud", "Spotify", "Google Search", "Google Play", "Football", "News", "Trim Video", "Trim Audio", "Video Shot", "Extract Audio", "Edit Duration", "Music Info", "Tron Checker", "Rotater", "Convert Date", "Cover File"],
    "Convert": ["Convert Video", "Convert Photo", "Filter Photo", "Filter Video", "Collage Photo", "Combine Photo", "ReSize Photo", "Bw Photo", "Invert Photo", "Color Photo", "Flip Photo", "Round Photo", "Swirl Photo", "Instagram Filter"],
    "Fun": ["Bank Card", "Wikipedia", "Poem", "FakeMail", "Password", "Number To Word", "Sign", "Copy Sticker", "Len", "Contact", "Emojis", "Fake Contact", "Doz", "Chess", "4inARow"],
    "Account": ["My Info", "Share Me", "Edit Profile", "Set Profile", "Random Music", "Clean Blocks", "Name Time", "Bio Time", "My Stickers", "Left", "Chats Count", "Del Profiles", "Clean Profiles", "Add Contacts", "Del Contacts", "Clean Gifs", "Clean Stickers", "Global Search", "Online", "Privacy"],
    "Groups": ["Chat Info", "Ban", "Kick", "Mute", "Get Joins", "Get Lefts", "Get Users", "Chat Stories", "Invite VC", "Stats", "Search", "Delete Msg", "Clean Between", "Welcome", "GoodBy", "Comment", "Slow Mode", "Auto Join", "Auto Leave", "Channel Sign"],
    "Private": ["MutePv", "LockPv", "Anti Spam", "Media Save", "Timer Save", "Clean Medias", "Filter Pv", "Pv Mute"],
    "Users": ["User Info", "Get Profiles", "Get Stories", "Copy Profile", "Get Content"],
    "Media": ["Instagram Filter", "Image Slicer", "Screen Shot", "Convert Photo", "Convert Video", "Extract Audio", "Pdf To Image", "QrCode", "Collage Photo", "Combine Photo", "RemoveBg", "OcrApi"],
}
CATEGORY_FA = {}
CATEGORY_ICONS = {
    "Setting": "⚙️", "Manage": "📊", "Tools": "🛠", "Practical": "🔧", "Usage": "🌐",
    "Convert": "🔄", "Fun": "🎉", "Account": "👤", "Groups": "👥", "Private": "💬",
    "Users": "🙋", "Media": "🖼", "Other": "📦", "Variables": "📋",
}
ALIASES = {
    "UrlUpload": "UUpload", "URL Upload": "UUpload", "Ocr": "OcrApi",
    "Logo": "LogoMark", "Bw Photo": "FilterPhoto", "Trim Video": "TrimMedia",
    "Trim Audio": "TrimMedia", "Edit Duration": "TrimMedia", "Music Info": "iMDb",
    "FakeMail": "FakeMail", "Password": "GenPassword", "Emojis": "EmojiEdit",
    "Contact": "CreateContact", "Add Contacts": "CreateContact", "Set Profile": "EditProfile",
    "Set Profile": "EditProfile", "Pv Mute": "PvMuter", "Stats": "ChatStats",
    "Search": "Searcher", "Ban": "BanUsers", "Kick": "KickUsers", "Mute": "MuteUsers",
    "Left": "LeftAll", "Clean Profiles": "DelProfiles", "Clean Profiles": "DelProfiles",
    "Invite VC": "Vcinvite", "Realm": "MainManage", "BackUp": "BackUp",
}

def _norm(value):
    return re.sub(r"[^a-z0-9]", "", str(value).lower())

def _language(event):
    account = getattr(event.client, "user", None) or event.client
    return get_language("self", account_db=getattr(account, "DB", None) or getattr(event.client, "DB", None), global_db=client.DB)

def _t(language, key, default=None, **values):
    return plugin_text("mainhelp", key, language, default=default or key, **values)

def _category_label(language, category):
    return _t(language, "category_" + str(category), str(category))

def _category_data():
    names = sorted((name for name, info in client.HELP.items() if isinstance(info, dict)), key=str.casefold)
    by_norm = {_norm(name): name for name in names}
    categories = {}
    assigned = set()
    for category, seed_names in CATEGORY_SEEDS.items():
        selected = []
        for seed in seed_names:
            target = ALIASES.get(seed, seed)
            actual = by_norm.get(_norm(target)) or by_norm.get(_norm(seed))
            if actual and actual not in assigned:
                selected.append(actual)
                assigned.add(actual)
        if selected:
            categories[category] = selected
    variable_names = [name for name in VARIEBELS if name in client.HELP and name not in assigned]
    if variable_names:
        categories["Variables"] = variable_names
        assigned.update(variable_names)
    remaining = [name for name in names if name not in assigned and name != __NAME__]
    if remaining:
        categories["Other"] = remaining
    return categories

def _all_commands():
    result = []
    for plugin, info in client.HELP.items():
        if not isinstance(info, dict):
            continue
        for command, details in (info.get("Commands") or {}).items():
            result.append((plugin, command.replace("{CMD}", client.CMD), details))
    return result

def _meta(info, key, language):
    en = info.get(key) or ""
    fa = info.get(key + "_fa")
    if isinstance(en, dict):
        fa = fa or en.get("fa")
        en = en.get("en") or ""
    if isinstance(fa, dict):
        fa = fa.get(language) or fa.get("fa") or fa.get("en")
    if language == "fa":
        if fa:
            return str(fa)
        return _t(language, "missing_fa", _t(language, "missing_fa_short", "توضیح فارسی ثبت نشده است.")) if en else ""
    return str(en)

def _localized(value, language):
    if isinstance(value, dict):
        en = value.get("en") or ""
        fa = value.get("fa")
        if language == "fa":
            return str(fa or "توضیح فارسی ثبت نشده است.")
        return str(en or fa)
    if language == "fa" and isinstance(value, str) and value and not any("\u0600" <= char <= "\u06FF" for char in value):
        return _t(language, "missing_fa_short", "متن فارسی ثبت نشده است.")
    return str(value or "")

def _category_for(plugin, categories=None):
    categories = categories or _category_data()
    for category, plugins in categories.items():
        if plugin in plugins:
            return category
    return "Other"

def _paginate(items, page, size=12):
    total = max(1, math.ceil(len(items) / size))
    page = max(1, min(int(page), total))
    start = (page - 1) * size
    return items[start:start + size], page, total

def _plugin_count(categories):
    return sum(len(items) for items in categories.values())

def _command_count():
    return len(_all_commands())

def _home_text(event, categories):
    language = _language(event)
    mention = client.functions.mention(getattr(getattr(event.client, "user", None), "me", None) or getattr(event.client, "me", None))
    if language == "fa":
        return (
            _t(language, "home_title_fa", "🌌 **مرکز راهنمای TNT SELF**\n\n👤 {mention}", mention=mention)
            + f"\n📦 **{_plugin_count(categories)}** پلاگین · 🗂 **{len(categories)}** دسته · "
            + _t(language, "home_hint_fa", "⌨️ **{commands}** دستور\n\n✨ برای شروع یک دسته را انتخاب کن یا با دستور Help search جستجو کن.", commands=_command_count())
        )
    return (
        _t(language, "home_title_en", "🌌 **TNT SELF · HELP CENTER**\n\n👤 {mention}", mention=mention)
        + f"\n📦 **{_plugin_count(categories)}** plugins · 🗂 **{len(categories)}** categories · "
        + _t(language, "home_hint_en", "⌨️ **{commands}** commands\n\n✨ Choose a category or use Help search.", commands=_command_count())
    )

def _home_buttons(event, categories):
    language = _language(event)
    buttons = []
    for category, plugins in categories.items():
        label = _category_label(language, category)
        buttons.append(Button.inline(f"{CATEGORY_ICONS.get(category, '📁')} {label} · {len(plugins)}",
                                     data=f"GetCategory:{category}:1"))
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    close = _t(language, "close", "✖️ بستن" if language == "fa" else "✖️ Close")
    rows.append([Button.inline(close, data="CloseHelp")])
    return rows

def _plugin_text(plugin, language, categories):
    info = client.HELP.get(plugin)
    if not isinstance(info, dict):
        return _t(language, "plugin_missing", "راهنمای پلاگین در دسترس نیست." if language == "fa" else "Plugin help is unavailable.")
    category = _category_for(plugin, categories)
    label = CATEGORY_FA.get(category, category) if language == "fa" else category
    lines = [f"{CATEGORY_ICONS.get(category, '🔹')} **{plugin}**",
             (_t(language, "breadcrumb", "⌂ مرکز راهنما" if language == "fa" else "⌂ Help Center")) + "  ›  " + label + "  ›  " + plugin,
             "⊱┈──────╌ ❈ ╌──────┈⊰", _meta(info, "Help", language),
             "⊱┈──────╌ ❈ ╌──────┈⊰"]
    commands = info.get("Commands") or {}
    if not commands:
        lines.append(_t(language, "no_commands", "برای این پلاگین دستوری در راهنما ثبت نشده است." if language == "fa" else "No commands are documented for this plugin."))
    for index, (command, details) in enumerate(commands.items(), 1):
        command = str(command).replace("{CMD}", client.CMD)
        lines.append(f"\n**{index}.** `{command}`")
        if not isinstance(details, dict):
            if details:
                lines.append("   ┗ " + _localized(details, language))
            continue
        description = _meta(details, "Help", language)
        if description:
            lines.append("   ┗ 💬 " + description)
        for name, desc in (details.get("Input") or {}).items():
            lines.append("   ┗ ✏️ " + str(name) + " → " + _localized(desc, language))
        getid = details.get("Getid")
        if getid:
            getid_text = details.get("Getid_fa") if language == "fa" else getid
            lines.append("   ┗ 🆔 " + str(getid_text or (_t(language, "getid_fallback", "برای دریافت شناسه، به پیام یا کاربر موردنظر پاسخ بده." if language == "fa" else getid))))
        reply = details.get("Reply")
        if reply:
            prefix = _t(language, "reply_prefix", "پاسخ به: " if language == "fa" else "Reply to: ")
            translated = {"Message": "پیام", "Media": "رسانه", "Text": "متن"}
            values = [translated.get(str(item), str(item)) if language == "fa" else str(item) for item in reply]
            lines.append("   ┗ ↩️ " + prefix + " / ".join(values))
        variables = details.get("Vars")
        if variables:
            prefix = _t(language, "variables_prefix", "متغیرها: " if language == "fa" else "Variables: ")
            lines.append("   ┗ 📍 " + prefix + " · ".join(map(str, variables)))
        note = details.get("Note")
        if note:
            note_text = details.get("Note_fa") if language == "fa" else note
            lines.append("   ┗ 📝 " + str(note_text or (_t(language, "note_fallback", "یادداشتی برای این دستور ثبت نشده است." if language == "fa" else note))))
        if index < len(commands):
            lines.append("┈┄─ · ─┄┈")
    lines.append("\n⊱┈──────╌ ❈ ╌──────┈⊰")
    text = "\n".join(str(line) for line in lines if line is not None)
    return text[:3900]

def _search(query, limit=10):
    query = query.strip().casefold()
    if not query:
        return []
    scored = []
    for plugin, info in client.HELP.items():
        if not isinstance(info, dict):
            continue
        score = 0
        name = plugin.casefold()
        if name == query:
            score = 100
        elif name.startswith(query):
            score = 80
        elif query in name:
            score = 65
        for command, details in (info.get("Commands") or {}).items():
            rendered = command.replace("{CMD}", client.CMD).casefold()
            if query == rendered.lstrip(client.CMD).split()[0].casefold():
                score = max(score, 95)
            elif query in rendered:
                score = max(score, 70)
            if isinstance(details, dict):
                desc = str(details.get("Help") or "").casefold()
                if query in desc:
                    score = max(score, 35)
        if score:
            scored.append((score, plugin))
    if not scored:
        close = get_close_matches(query, list(client.HELP), n=limit, cutoff=0.38)
        return close
    scored.sort(key=lambda item: (-item[0], item[1].casefold()))
    return [plugin for _, plugin in scored[:limit]]

def _search_text(query, matches, language):
    query = query[:240]
    title = _t(language, "search_title", "🔎 **نتایج جستجو**" if language == "fa" else "🔎 **SEARCH RESULTS**")
    prompt = _t(language, "search_empty", "نتیجه‌ای پیدا نشد." if language == "fa" else "No matching plugins or commands were found.")
    return f"{title}\n\n{query}\n\n" + _t(language, "match_count", "**{count}** مورد" if language == "fa" else "**{count}** matches", count=len(matches)) if matches else f"{title}\n\n{prompt}"

@client.Command(command=r"Help ?(.*)?")
async def help(event):
    language = _language(event)
    query = (event.pattern_match.group(1) or "").strip()
    if query:
        if query.casefold() == "categories":
            categories = _category_data()
            rows = [_t(language, "categories_title", "🗂 **دسته‌بندی‌های راهنما**" if language == "fa" else "🗂 **HELP CATEGORIES**"), ""]
            for category, plugins in categories.items():
                label = CATEGORY_FA.get(category, category) if language == "fa" else category
                rows.append(f"{CATEGORY_ICONS.get(category, '📁')} **{label}:** {len(plugins)}")
            return await event.edit("\n".join(rows))
        if query.casefold().startswith("search "):
            query = query[7:].strip()
        exact = None
        normalized = _norm(query)
        for name in client.HELP:
            if _norm(name) == normalized:
                exact = name
                break
        if exact:
            categories = _category_data()
            return await event.edit(_plugin_text(exact, language, categories))
        matches = _search(query)
        if not matches:
            return await event.edit(_t(language, "search_no_result_fa" if language == "fa" else "search_no_result_en", "🔎 برای «{query}» نتیجه‌ای پیدا نشد." if language == "fa" else "🔎 Nothing found for “{query}”.", query=query))
        categories = _category_data()
        buttons = []
        for plugin in matches:
            category = _category_for(plugin, categories)
            buttons.append([Button.inline(f"• {plugin} •", data=f"GetHelp:{plugin}:{category}:1")])
        buttons.append([Button.inline(_t(language, "close", "✖️ بستن" if language == "fa" else "✖️ Close"), data="CloseHelp")])
        await event.edit(_search_text(query, matches, language), buttons=buttons)
        return
    await event.edit(_t(language, "wait", "⏳ لطفاً صبر کن..." if language == "fa" else "⏳ Please wait..."))
    try:
        result = await event.client.inline_query(client.bot.me.username, "Help")
        if not result:
            return await event.edit(_t(language, "unavailable", "مرکز راهنما در دسترس نیست." if language == "fa" else "Help Center is unavailable."))
        await result[0].click(event.chat_id)
        await event.delete()
    except Exception as exc:
        await event.edit(_t(language, "open_error", "باز کردن راهنما ناموفق بود: " if language == "fa" else "Could not open Help Center: ") + str(exc)[:160])

@client.Inline(pattern="Help")
async def inlinehelp(event):
    language = _language(event)
    categories = _category_data()
    mention = client.functions.mention(getattr(getattr(event.client, "user", None), "me", None))
    await event.answer([event.builder.article("TNT SELF · Help Center", text=_home_text(event, categories), buttons=_home_buttons(event, categories))])

@client.Callback(data=r"^Help$")
async def callhelp(event):
    categories = _category_data()
    await event.edit(text=_home_text(event, categories), buttons=_home_buttons(event, categories))

@client.Callback(data=r"GetCategory:([^:]+):(\d+)")
async def getcategory(event):
    language = _language(event)
    category = event.data_match.group(1).decode("utf-8")
    page = int(event.data_match.group(2).decode("utf-8"))
    categories = _category_data()
    if category not in categories:
        return await event.answer(_t(language, "category_missing", "دسته‌بندی پیدا نشد." if language == "fa" else "Category not found."), alert=True)
    plugins, page, total = _paginate(categories[category], page)
    label = CATEGORY_FA.get(category, category) if language == "fa" else category
    title = f"📚 **{label}**\n\n📍 {page}/{total}\n"
    prompt = _t(language, "choose_plugin", "یک پلاگین را انتخاب کن:" if language == "fa" else "Choose a plugin:")
    buttons = [[Button.inline(f"• {name} •", data=f"GetHelp:{name}:{category}:{page}") for name in plugins[i:i + 2]]
               for i in range(0, len(plugins), 2)]
    nav = []
    if page > 1:
        nav.append(Button.inline(_t(language, "previous", "◀️ قبلی" if language == "fa" else "◀️ Prev"), data=f"GetCategory:{category}:{page-1}"))
    nav.append(Button.inline(f"📄 {page}/{total}", data="HelpEmpty"))
    if page < total:
        nav.append(Button.inline(_t(language, "next", "بعدی ▶️" if language == "fa" else "Next ▶️"), data=f"GetCategory:{category}:{page+1}"))
    if nav:
        buttons.append(nav)
    buttons.append([Button.inline(_t(language, "back_button", "↩️ بازگشت" if language == "fa" else "↩️ Back"), data="Help"),
                    Button.inline(_t(language, "close", "✖️ بستن" if language == "fa" else "✖️ Close"), data="CloseHelp")])
    await event.edit(text=title + "\n" + prompt, buttons=buttons)

@client.Callback(data=r"GetHelp:([^:]+):([^:]+):(\d+)")
async def getplugin(event):
    language = _language(event)
    plugin = event.data_match.group(1).decode("utf-8")
    category = event.data_match.group(2).decode("utf-8")
    return_page = int(event.data_match.group(3).decode("utf-8"))
    categories = _category_data()
    if plugin not in client.HELP:
        return await event.answer(_t(language, "plugin_help_missing", "راهنمای پلاگین پیدا نشد." if language == "fa" else "Plugin help not found."), alert=True)
    text = _plugin_text(plugin, language, categories)
    buttons = [[Button.inline(_t(language, "back_button", "↩️ بازگشت" if language == "fa" else "↩️ Back"), data=f"GetCategory:{category}:{return_page}"),
                Button.inline(_t(language, "home_button", "🏠 خانه" if language == "fa" else "🏠 Home"), data="Help")],
               [Button.inline(_t(language, "close", "✖️ بستن" if language == "fa" else "✖️ Close"), data="CloseHelp")]]
    await event.edit(text=text, buttons=buttons)

@client.Callback(data=r"^HelpEmpty$")
async def help_empty(event):
    await event.answer()

@client.Callback(data=r"^CloseHelp$")
async def closehelp(event):
    language = _language(event)
    await event.edit(_t(language, "closed", "👋 **مرکز راهنما بسته شد؛ هر زمان خواستی برگرد!**" if language == "fa" else "👋 **Help Center closed — see you soon!**"))
