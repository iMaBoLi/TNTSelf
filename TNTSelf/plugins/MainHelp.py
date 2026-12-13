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
    "Help": plugin_text("mainhelp", "meta_help", "en"),
    "Help_fa": plugin_text("mainhelp", "meta_help", "fa"),
    "Commands": {
        "{CMD}Help": {"Help": plugin_text("mainhelp", "meta_command", "en"), "Help_fa": plugin_text("mainhelp", "meta_command", "fa")},
        "{CMD}Help <Name>": {"Help": plugin_text("mainhelp", "meta_plugin", "en"), "Help_fa": plugin_text("mainhelp", "meta_plugin", "fa")},
        "{CMD}Help search <Query>": {"Help": plugin_text("mainhelp", "meta_search", "en"), "Help_fa": plugin_text("mainhelp", "meta_search", "fa")},
        "{CMD}Help stats": {"Help": "Show plugin/command statistics and a tip.", "Help_fa": "نمایش آمار پلاگین‌ها و دستورات به‌همراه یک نکته."},
        "{CMD}Help new": {"Help": "List recently upgraded plugins.", "Help_fa": "فهرست پلاگین‌های ارتقایافته اخیر."},
        "{CMD}Help favs": {"Help": "Show your favorite plugins (⭐ inside plugin pages).", "Help_fa": "نمایش پلاگین‌های علاقه‌مندی (⭐ داخل صفحه پلاگین)."},
        "{CMD}Help categories": {"Help": plugin_text("mainhelp", "meta_categories", "en"), "Help_fa": plugin_text("mainhelp", "meta_categories", "fa")},
    },
}
client.HELP.update({__NAME__: __INFO__})

CATEGORY_SEEDS = {
    "Setting": ["Help", "Panel", "Self", "Bot", "Ping", "Info", "Usage", "Lists", "Manage", "Realm", "BackUp", "Save", "Similar", "Privacy", "Health", "Main Manage"],
    "Manage": ["Quick", "Spector", "Calculator", "White", "Black", "MarkRead", "Monshi", "Monshi Pv", "Offline Monshi", "Enemy", "Foshs", "Auto", "Love", "Echo", "Timer", "Until"],
    "Tools": ["Text Studio", "File Digest", "Link Preview", "Unzip", "Translate", "Time", "Gemini", "Shazam", "Currency Price", "Crypto Price", "Market Prices", "PDF To Image", "QrCode", "Upload Site", "UrlUpload", "SpeechText", "RemoveBg", "Ocr", "Logo", "Image Slicer", "Screen Shot", "Ai Image", "Weather", "Country Info", "Digikala", "Pinterest", "Unsplash", "Pixabay", "Calculator"],
    "Practical": ["Action", "Copy Action", "Edit Modes", "Anti Forward", "Anti Edit", "Auto Edit", "Smart Edit", "Auto Delete", "Auto Translate", "Get Content", "Reaction", "Repeat", "Replace", "Emoji", "Poker"],
    "Usage": ["Youtube", "Instagram", "Github", "Aparat", "iMDb", "SoundCloud", "Spotify", "Google Search", "Google Play", "Football", "News", "Trim Video", "Trim Audio", "Video Shot", "Extract Audio", "Edit Duration", "Music Info", "Tron Checker", "Rotater", "Convert Date", "Cover File"],
    "Convert": ["Convert Video", "Convert Photo", "Photo Lab", "Filter Video", "Collage Photo", "Combine Photo", "ReSize Photo", "Bw Photo", "Invert Photo", "Color Photo", "Flip Photo", "Round Photo", "Swirl Photo", "Instagram Filter"],
    "Fun": ["Bank Card", "Wikipedia", "Poem", "FakeMail", "Password", "Number To Word", "Sign", "Copy Sticker", "Len", "Contact", "Emojis", "Fake Contact", "Doz", "Chess", "4inARow"],
    "Account": ["My Info", "Share Me", "Edit Profile", "Set Profile", "Random Music", "Clean Blocks", "Name Time", "Bio Time", "My Stickers", "Left", "Chats Count", "Del Profiles", "Clean Profiles", "Add Contacts", "Del Contacts", "Clean Gifs", "Clean Stickers", "Global Search", "Online", "Privacy"],
    "Groups": ["Chat Info", "Ban", "Kick", "Mute", "Get Joins", "Get Lefts", "Get Users", "Chat Stories", "Invite VC", "Stats", "Search", "Delete Msg", "Clean Between", "Welcome", "GoodBy", "Comment", "Slow Mode", "Auto Join", "Auto Leave", "Channel Sign"],
    "Private": ["MutePv", "LockPv", "Anti Spam", "Media Save", "Timer Save", "Clean Medias", "Filter Pv", "Pv Mute"],
    "Users": ["User Info", "Get Profiles", "Get Stories", "Copy Profile", "Get Content"],
    "Media": ["Photo Lab", "Image Slicer", "Screen Shot", "Convert Photo", "Convert Video", "Extract Audio", "Pdf To Image", "QrCode", "Collage Photo", "Combine Photo", "RemoveBg", "OcrApi"],
}
CATEGORY_FA = {}
CATEGORY_ICONS = {
    "Setting": "⚙️", "Manage": "📊", "Tools": "🛠", "Practical": "🔧", "Usage": "🌐",
    "Convert": "🔄", "Fun": "🎉", "Account": "👤", "Groups": "👥", "Private": "💬",
    "Users": "🙋", "Media": "🖼", "Other": "📦", "Variables": "📋",
}
ALIASES = {
    "UrlUpload": "UUpload", "URL Upload": "UUpload", "Ocr": "OcrApi",
    "Logo": "LogoMark", "Bw Photo": "Photo Lab", "Instagram Filter": "Photo Lab", "Filter Photo": "Photo Lab", "Gold Price": "Market Prices", "Coin Price": "Market Prices", "Trim Video": "TrimMedia",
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
    return _t(language, "category_" + str(category))


EXTRA = {
    "search": ("🔍 Search", "🔍 جستجو"), "favorites": ("⭐ Favorites", "⭐ علاقه‌مندی‌ها"), "stats": ("📈 Statistics", "📈 آمار"),
    "new": ("🆕 Newly upgraded", "🆕 به‌روزرسانی‌های اخیر"), "fav_add": ("⭐ Add to favorites", "⭐ افزودن به علاقه‌مندی‌ها"),
    "fav_del": ("💔 Remove favorite", "💔 حذف از علاقه‌مندی‌ها"), "fav_empty": ("No favorites yet. Open a plugin and tap ⭐.", "هنوز علاقه‌مندی‌ای ندارید. یک پلاگین را باز کنید و ⭐ را بزنید."),
    "fav_title": ("⭐ **Your favorites**", "⭐ **علاقه‌مندی‌های شما**"), "stats_title": ("📈 **Help statistics**", "📈 **آمار راهنما**"),
    "new_title": ("🆕 **Recently upgraded plugins**", "🆕 **پلاگین‌های ارتقایافته اخیر**"), "tip": ("💡 Tip:", "💡 نکته:"),
    "fav_added": ("Added to favorites", "به علاقه‌مندی‌ها اضافه شد"), "fav_removed": ("Removed from favorites", "از علاقه‌مندی‌ها حذف شد"),
    "search_hint": ("Type a plugin or command name after the inline prompt.", "بعد از پرامپت اینلاین، نام پلاگین یا دستور را بنویسید."),
    "total_plugins": ("Plugins", "پلاگین‌ها"), "total_commands": ("Commands", "دستورات"), "total_categories": ("Categories", "دسته‌ها"),
    "biggest": ("Largest categories", "بزرگ‌ترین دسته‌ها"), "inline_none": ("No results", "نتیجه‌ای یافت نشد"),
}
RECENT = ["Football", "Market Prices", "Photo Lab", "Filter Video", "Image Slicer", "Help", "Panel", "Manage"]
TIPS_EN = ["Use .Help search <word> to find any command quickly.", "Tap ⭐ inside a plugin page to pin it to your favorites.",
           "Use .SPPreview on a photo to see every filter at once.", "Use .SFoot PL to open a league directly.",
           "Use .SGoldCalc 10 18 to value 10 grams of 18K gold."]
TIPS_FA = ["با .Help search <کلمه> هر دستوری را سریع پیدا کنید.", "داخل صفحه هر پلاگین ⭐ را بزنید تا در علاقه‌مندی‌ها بماند.",
           "با .SPPreview روی عکس، همه فیلترها را یکجا ببینید.", "با .SFoot PL مستقیم لیگ برتر را باز کنید.",
           "با .SGoldCalc 10 18 ارزش ۱۰ گرم طلای ۱۸ را حساب کنید."]

def _x(language, key, **values):
    pair = EXTRA[key]
    text = pair[1] if language == "fa" else pair[0]
    return text.format(**values) if values else text

def _favdb(event):
    account = getattr(event.client, "user", None) or event.client
    return getattr(account, "DB", None) or getattr(event.client, "DB", None)

def _favorites(event):
    db = _favdb(event)
    try:
        values = db.get_key("HELP_FAVORITES") if db else []
    except Exception:
        values = []
    return [v for v in (values or []) if isinstance(v, str) and v in client.HELP]

def _set_favorites(event, values):
    db = _favdb(event)
    if db:
        db.set_key("HELP_FAVORITES", list(dict.fromkeys(values))[:30])

def _stats_text(language, categories):
    commands = _command_count()
    lines = [_x(language, "stats_title"), "",
             f"🧩 {_x(language, 'total_plugins')}: **{_plugin_count(categories)}**",
             f"⌨️ {_x(language, 'total_commands')}: **{commands}**",
             f"🗂 {_x(language, 'total_categories')}: **{len(categories)}**", "", f"**{_x(language, 'biggest')}**"]
    for category, plugins in sorted(categories.items(), key=lambda item: -len(item[1]))[:6]:
        lines.append(f"{CATEGORY_ICONS.get(category, '📁')} {_category_label(language, category)}: {len(plugins)}")
    tips = TIPS_FA if language == "fa" else TIPS_EN
    lines += ["", _x(language, "tip") + " " + tips[commands % len(tips)]]
    return "\n".join(lines)

def _list_buttons(language, plugins, categories, back="Help"):
    rows = [[Button.inline(f"• {name} •", data=f"GetHelp:{name}:{_category_for(name, categories)}:1") for name in plugins[i:i + 2]]
            for i in range(0, len(plugins), 2)]
    rows.append([Button.inline(_t(language, "home_button"), data="Help"), Button.inline(_t(language, "close"), data="CloseHelp")])
    return rows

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
        return _t(language, "missing_fa") if en else ""
    return str(en)

def _localized(value, language):
    if isinstance(value, dict):
        en = value.get("en") or ""
        fa = value.get("fa")
        if language == "fa":
            return str(fa or _t(language, "missing_fa_short"))
        return str(en or fa)
    if language == "fa" and isinstance(value, str) and value and not any("\u0600" <= char <= "\u06FF" for char in value):
        return _t(language, "missing_fa_short")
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

THEMES = {
    "classic": ("ᯓ", "▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭"), "elegant": ("✧", "•───────────────────•"), "modern": ("▸", "▰▰▰▰▰▰▰▰▰▰▰▰"),
    "minimal": ("·", "─────────────────────"), "neon": ("⚡", "╍╍╍╍╍╍╍╍╍╍╍╍╍╍"), "nature": ("🌿", "∼∼∼∼∼∼∼∼∼∼∼∼∼∼"),
}
COMMANDS_PER_PAGE = 4
RECENT_LIMIT = 5
EXTRA.update({
    "home_title": ("TNT SELF · HELP CENTER", "TNT SELF · مرکز راهنما"),
    "welcome": ("Welcome", "خوش آمدید"), "browse": ("Browse a category, search, or jump to a recent plugin.",
                                                    "یک دسته را باز کنید، جستجو کنید یا به یک پلاگین اخیر بروید."),
    "recent": ("🕘 Recent", "🕘 اخیراً دیده‌شده"), "overview": ("Overview", "نمای کلی"), "categories": ("Categories", "دسته‌ها"),
    "page": ("Page", "صفحه"), "command_n": ("commands", "دستور"), "cmd_lookup": ("Command match", "تطابق دستور"),
    "related": ("Related", "مرتبط"), "choose": ("Choose a plugin:", "یک پلاگین را انتخاب کنید:"),
    "plugins_word": ("plugins", "پلاگین"), "prefix": ("Prefix", "پیشوند"),
})

def _theme(event):
    db = _favdb(event)
    try:
        name = (db.get_key("PANEL_THEME") if db else None) or "classic"
    except Exception:
        name = "classic"
    return THEMES.get(name, THEMES["classic"])

def _card(event, title):
    deco, line = _theme(event)
    return f"╭{line}╮\n      {deco} **{title}** {deco}\n╰{line}╯"

def _recent(event):
    db = _favdb(event)
    try:
        values = db.get_key("HELP_RECENT") if db else []
    except Exception:
        values = []
    return [v for v in (values or []) if isinstance(v, str) and v in client.HELP]

def _push_recent(event, plugin):
    db = _favdb(event)
    if not db:
        return
    values = [plugin] + [v for v in _recent(event) if v != plugin]
    try:
        db.set_key("HELP_RECENT", values[:RECENT_LIMIT])
    except Exception:
        pass

def _one_line(info, language, limit=58):
    text = _meta(info, "Help", language) if isinstance(info, dict) else ""
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[:limit - 1] + "…"

def _command_name(command):
    token = str(command).replace("{CMD}", "").strip().split(" ")[0]
    return re.sub(r"<.*|\[.*", "", token).strip()

def _find_by_command(query):
    """Return plugins that own an exact command word (case-insensitive)."""
    wanted = str(query).lstrip(client.CMD).strip().casefold()
    if not wanted:
        return []
    found = []
    for plugin, info in client.HELP.items():
        if not isinstance(info, dict):
            continue
        for command in (info.get("Commands") or {}):
            name = _command_name(command).casefold()
            if name == wanted or (("<" in str(command)) and wanted.startswith(name) and name and len(name) >= 3 and name != wanted[:2]):
                found.append(plugin)
                break
    return found


def _home_text(event, categories):
    language = _language(event)
    account = getattr(event.client, "user", None)
    me = getattr(account, "me", None) or getattr(event.client, "me", None)
    mention = client.functions.mention(me) if me else "—"
    deco, line = _theme(event)
    lines = [_card(event, _x(language, "home_title")), "",
             f"👤 **{_x(language, 'welcome')}:** {mention}",
             f"🧩 **{_x(language, 'total_plugins')}:** {_plugin_count(categories)}   ⌨️ **{_x(language, 'total_commands')}:** {_command_count()}",
             f"🗂 **{_x(language, 'total_categories')}:** {len(categories)}   🔑 **{_x(language, 'prefix')}:** `{client.CMD}`",
             "", line, _x(language, "browse")]
    recent = _recent(event)[:3]
    if recent:
        lines += ["", "**" + _x(language, "recent") + "**  " + " · ".join(f"`{name}`" for name in recent)]
    return "\n".join(lines)

def _home_buttons(event, categories):
    language = _language(event)
    buttons = []
    for category, plugins in categories.items():
        label = _category_label(language, category)
        buttons.append(Button.inline(f"{CATEGORY_ICONS.get(category, '📁')} {label} · {len(plugins)}",
                                     data=f"GetCategory:{category}:1"))
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    recent = _recent(event)[:2]
    if recent:
        rows.insert(0, [Button.inline("🕘 " + name[:24], data=f"GetHelp:{name}:{_category_for(name, categories)}:1") for name in recent])
    close = _t(language, "close")
    rows.append([Button.inline(_t(language, "all_commands"), data="GetCommands:1")])
    rows.append([Button.switch_inline(_x(language, "search"), query="HelpSearch ", same_peer=True),
                 Button.inline(_x(language, "favorites"), data="HelpFavs")])
    rows.append([Button.inline(_x(language, "new"), data="HelpNew"), Button.inline(_x(language, "stats"), data="HelpStats")])
    rows.append([Button.inline(close, data="CloseHelp")])
    return rows

def _plugin_page(plugin, language, categories, page=1, event=None):
    info = client.HELP.get(plugin)
    if not isinstance(info, dict):
        return _t(language, "plugin_missing"), 1, 1
    category = _category_for(plugin, categories)
    label = _category_label(language, category)
    commands = list((info.get("Commands") or {}).items())
    total = max(1, math.ceil(len(commands) / COMMANDS_PER_PAGE))
    page = max(1, min(int(page), total))
    chunk = commands[(page - 1) * COMMANDS_PER_PAGE:page * COMMANDS_PER_PAGE]
    base = (page - 1) * COMMANDS_PER_PAGE
    divider = "⊱┈──────╌ ❈ ╌──────┈⊰"
    header = _card(event, plugin) if event is not None else f"**{plugin}**"
    lines = [header, f"{_t(language, 'breadcrumb')}  ›  {CATEGORY_ICONS.get(category, '🔹')} {label}  ›  {plugin}", divider,
             "💠 " + _meta(info, "Help", language), f"⌨️ {len(commands)} {_x(language, 'command_n')}  ·  📄 {page}/{total}", divider]
    if not commands:
        lines.append(_t(language, "no_commands"))
    for offset, (command, details) in enumerate(chunk, 1):
        index = base + offset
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
            lines.append("   ┗ 🆔 " + str(getid_text or _t(language, "getid_fallback")))
        reply = details.get("Reply")
        if reply:
            values = [_t(language, "reply_" + str(item).lower()) for item in reply]
            lines.append("   ┗ ↩️ " + _t(language, "reply_prefix") + " / ".join(values))
        variables = details.get("Vars")
        if variables:
            shown = list(map(str, variables))
            more = f" … (+{len(shown) - 40})" if len(shown) > 40 else ""
            lines.append("   ┗ 📍 " + _t(language, "variables_prefix") + " · ".join(shown[:40]) + more)
        note = details.get("Note")
        if note:
            note_text = details.get("Note_fa") if language == "fa" else note
            lines.append("   ┗ 📝 " + str(note_text or _t(language, "note_fallback")))
    lines.append("\n" + divider)
    return "\n".join(str(line) for line in lines if line is not None)[:3900], page, total

def _plugin_text(plugin, language, categories):
    return _plugin_page(plugin, language, categories)[0]

def _plugin_buttons(event, language, plugin, category, return_page, page, total):
    favs = _favorites(event)
    is_fav = plugin in favs
    rows = []
    if total > 1:
        nav = []
        if page > 1:
            nav.append(Button.inline(_t(language, "previous"), data=f"GetHelpPage:{plugin}:{category}:{return_page}:{page - 1}"))
        nav.append(Button.inline(f"📄 {page}/{total}", data="HelpEmpty"))
        if page < total:
            nav.append(Button.inline(_t(language, "next"), data=f"GetHelpPage:{plugin}:{category}:{return_page}:{page + 1}"))
        rows.append(nav)
    rows.append([Button.inline(_x(language, "fav_del" if is_fav else "fav_add"), data=f"HelpFav:{plugin}:{category}:{return_page}")])
    rows.append([Button.inline(_t(language, "back_button"), data=f"GetCategory:{category}:{return_page}"),
                 Button.inline(_t(language, "home_button"), data="Help")])
    rows.append([Button.inline(_t(language, "close"), data="CloseHelp")])
    return rows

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
    title = _t(language, "search_title")
    prompt = _t(language, "search_empty")
    return f"{title}\n\n{query}\n\n" + _t(language, "match_count", count=len(matches)) if matches else f"{title}\n\n{prompt}"

@client.Command(command=r"Help ?(.*)?")
async def help(event):
    language = _language(event)
    query = (event.pattern_match.group(1) or "").strip()
    if query:
        if query.casefold() in ("stats", "statistics"):
            return await event.edit(_stats_text(language, _category_data()))
        if query.casefold() in ("new", "recent"):
            names = [n for n in RECENT if n in client.HELP]
            return await event.edit(_x(language, "new_title") + "\n\n" + "\n".join(f"• **{n}** — {_meta(client.HELP[n], 'Help', language)[:90]}" for n in names))
        if query.casefold() in ("favs", "favorites", "fav"):
            favs = _favorites(event)
            return await event.edit(_x(language, "fav_title") + "\n\n" + ("\n".join(f"• **{n}**" for n in favs) if favs else _x(language, "fav_empty")))
        if query.casefold() == "categories":
            categories = _category_data()
            rows = [_t(language, "categories_title"), ""]
            for category, plugins in categories.items():
                label = _category_label(language, category)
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
        owners = _find_by_command(query)
        if owners:
            categories = _category_data()
            if len(owners) == 1:
                return await event.edit(_plugin_text(owners[0], language, categories))
            return await event.edit(_x(language, "cmd_lookup") + ": " + ", ".join(f"`{n}`" for n in owners))
        matches = _search(query)
        if not matches:
            return await event.edit(_t(language, "search_no_result_fa" if language == "fa" else "search_no_result_en", query=query))
        categories = _category_data()
        buttons = []
        for plugin in matches:
            category = _category_for(plugin, categories)
            buttons.append([Button.inline(f"• {plugin} •", data=f"GetHelp:{plugin}:{category}:1")])
        buttons.append([Button.inline(_t(language, "close"), data="CloseHelp")])
        await event.edit(_search_text(query, matches, language), buttons=buttons)
        return
    await event.edit(_t(language, "wait"))
    try:
        result = await event.client.inline_query(client.bot.me.username, "Help")
        if not result:
            return await event.edit(_t(language, "unavailable"))
        await result[0].click(event.chat_id)
        await event.delete()
    except Exception as exc:
        await event.edit(_t(language, "open_error") + str(exc)[:160])

@client.Inline(pattern=r"^Help$")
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
        return await event.answer(_t(language, "category_missing"), alert=True)
    plugins, page, total = _paginate(categories[category], page)
    label = _category_label(language, category)
    rows_text = [f"• **{name}** — {_one_line(client.HELP.get(name), language)}" for name in plugins]
    title = (_card(event, f"{CATEGORY_ICONS.get(category, '📚')} {label}") + f"\n\n🧩 {len(categories[category])} {_x(language, 'plugins_word')}  ·  📄 {page}/{total}\n\n"
             + "\n".join(rows_text))
    prompt = _x(language, "choose")
    buttons = [[Button.inline(f"• {name} •", data=f"GetHelp:{name}:{category}:{page}") for name in plugins[i:i + 2]]
               for i in range(0, len(plugins), 2)]
    nav = []
    if page > 1:
        nav.append(Button.inline(_t(language, "previous"), data=f"GetCategory:{category}:{page-1}"))
    nav.append(Button.inline(f"📄 {page}/{total}", data="HelpEmpty"))
    if page < total:
        nav.append(Button.inline(_t(language, "next"), data=f"GetCategory:{category}:{page+1}"))
    if nav:
        buttons.append(nav)
    buttons.append([Button.inline(_t(language, "back_button"), data="Help"),
                    Button.inline(_t(language, "close"), data="CloseHelp")])
    await event.edit(text=title + "\n" + prompt, buttons=buttons)

@client.Callback(data=r"^GetHelp:([^:]+):([^:]+):(\d+)$")
async def getplugin(event):
    language = _language(event)
    plugin = event.data_match.group(1).decode("utf-8")
    category = event.data_match.group(2).decode("utf-8")
    return_page = int(event.data_match.group(3).decode("utf-8"))
    categories = _category_data()
    if plugin not in client.HELP:
        return await event.answer(_t(language, "plugin_help_missing"), alert=True)
    _push_recent(event, plugin)
    text, page, total = _plugin_page(plugin, language, categories, 1, event)
    await event.edit(text=text, buttons=_plugin_buttons(event, language, plugin, category, return_page, page, total))

@client.Callback(data=r"^GetHelpPage:([^:]+):([^:]+):(\d+):(\d+)$")
async def getplugin_page(event):
    language = _language(event)
    plugin = event.data_match.group(1).decode("utf-8")
    category = event.data_match.group(2).decode("utf-8")
    return_page = int(event.data_match.group(3).decode("utf-8"))
    number = int(event.data_match.group(4).decode("utf-8"))
    if plugin not in client.HELP:
        return await event.answer(_t(language, "plugin_help_missing"), alert=True)
    text, page, total = _plugin_page(plugin, language, _category_data(), number, event)
    await event.edit(text=text, buttons=_plugin_buttons(event, language, plugin, category, return_page, page, total))

@client.Callback(data=r"^GetCommands:(\d+)$")
async def get_all_commands(event):
    language = _language(event)
    page = max(1, int(event.data_match.group(1).decode("utf-8")))
    commands = sorted(_all_commands(), key=lambda item: (item[0].casefold(), item[1].casefold()))
    size = 12
    total = max(1, math.ceil(len(commands) / size))
    page = min(page, total)
    current = commands[(page - 1) * size:page * size]
    lines = [_t(language, "commands_title", count=len(commands), page=page, total=total), ""]
    buttons = []
    for plugin, command, details in current:
        description = _meta(details, "Help", language) if isinstance(details, dict) else ""
        lines.append("• `" + command + "`")
        if description:
            lines.append("  └ " + description[:100])
        category = _category_for(plugin)
        buttons.append(Button.inline(plugin[:30], data=f"GetHelp:{plugin}:{category}:1"))
    rows = [buttons[i:i + 3] for i in range(0, len(buttons), 3)]
    nav = []
    if page > 1:
        nav.append(Button.inline(_t(language, "previous"), data=f"GetCommands:{page-1}"))
    nav.append(Button.inline(f"{page}/{total}", data="HelpEmpty"))
    if page < total:
        nav.append(Button.inline(_t(language, "next"), data=f"GetCommands:{page+1}"))
    rows.append(nav)
    rows.append([Button.inline(_t(language, "home_button"), data="Help"),
                 Button.inline(_t(language, "close"), data="CloseHelp")])
    await event.edit(text="\n".join(lines)[:3900], buttons=rows)

@client.Callback(data=r"^HelpEmpty$")
async def help_empty(event):
    await event.answer()

@client.Callback(data=r"^CloseHelp$")
async def closehelp(event):
    language = _language(event)
    await event.edit(_t(language, "closed"))


@client.Inline(pattern=r"HelpSearch(?:\s+(.*))?")
async def inline_help_search(event):
    language = _language(event)
    query = (event.pattern_match.group(1) or "").strip()
    categories = _category_data()
    matches = _search(query, 20) if query else sorted(client.HELP, key=str.casefold)[:20]
    results = []
    for index, plugin in enumerate(matches):
        info = client.HELP.get(plugin) or {}
        text = _plugin_text(plugin, language, categories)
        results.append(event.builder.article(plugin, description=_meta(info, "Help", language)[:90], text=text,
                                             buttons=[[Button.inline(_t(language, "home_button"), data="Help")]]))
    if not results:
        results.append(event.builder.article(_x(language, "inline_none"), text=_x(language, "inline_none")))
    await event.answer(results, cache_time=0)

@client.Callback(data=r"^HelpFavs$")
async def help_favorites(event):
    language = _language(event)
    favs = _favorites(event)
    text = _x(language, "fav_title") + ("" if favs else "\n\n" + _x(language, "fav_empty"))
    await event.edit(text=text, buttons=_list_buttons(language, favs, _category_data()))

@client.Callback(data=r"^HelpNew$")
async def help_new(event):
    language = _language(event)
    names = [n for n in RECENT if n in client.HELP]
    await event.edit(text=_x(language, "new_title"), buttons=_list_buttons(language, names, _category_data()))

@client.Callback(data=r"^HelpStats$")
async def help_stats(event):
    language = _language(event)
    await event.edit(text=_stats_text(language, _category_data()), buttons=[[Button.inline(_t(language, "home_button"), data="Help"),
                                                                           Button.inline(_t(language, "close"), data="CloseHelp")]])

@client.Callback(data=r"^HelpFav:([^:]+):([^:]+):(\d+)$")
async def help_toggle_favorite(event):
    language = _language(event)
    plugin = event.data_match.group(1).decode("utf-8")
    favs = _favorites(event)
    if plugin in favs:
        favs.remove(plugin)
        note = _x(language, "fav_removed")
    else:
        favs.append(plugin)
        note = _x(language, "fav_added")
    _set_favorites(event, favs)
    await event.answer(note)
    category = event.data_match.group(2).decode("utf-8")
    page = event.data_match.group(3).decode("utf-8")
    text, number, total = _plugin_page(plugin, language, _category_data(), 1, event)
    await event.edit(text=text, buttons=_plugin_buttons(event, language, plugin, category, int(page), number, total))
