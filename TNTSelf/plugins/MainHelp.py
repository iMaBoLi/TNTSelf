from __future__ import annotations

import asyncio
import math
import re
from difflib import get_close_matches
from TNTSelf.compat import Button
from pyrogram.types import InlineQueryResultArticle, InputTextMessageContent, InlineKeyboardMarkup
from TNTSelf import client
from .Variebels import VARIEBELS
from TNTSelf.functions.strings import themed

STRINGS = {
    "close": "✖️ Close",
    "plugin_missing": "Plugin Help Is Unavailable.",
    "no_commands": "No Commands Are Documented For This Plugin.",
    "breadcrumb": "⌂ Help Center",
    "search_title": "**֍ SEARCH RESULTS**",
    "search_empty": "No Matching Plugins Or Commands Were Found.",
    "wait": "**֍ Please Wait...**",
    "unavailable": "**֍ Help Center Is Unavailable.**",
    "open_error": "**֍ Could Not Open Help Center:** ",
    "category_missing": "Category Not Found.",
    "plugin_help_missing": "Plugin Help Not Found.",
    "closed": "**֍ Help Center Closed — See You Soon!**",
    "categories_title": "**֍ HELP CATEGORIES**",
    "search_no_result_en": "**֍ Nothing Found For “{query}”.**",
    "home_button": "🏠 Home",
    "back_button": "↩️ Back",
    "previous": "◀️ Prev",
    "next": "Next ▶️",
    "reply_prefix": "Reply To: ",
    "variables_prefix": "Variables: ",
    "getid_fallback": "Reply To The Target User Or Message To Get Its ID.",
    "note_fallback": "No Note Is Available For This Command.",
    "category_Setting": "Settings",
    "category_Manage": "Management",
    "category_AI": "Artificial Intelligence",
    "category_Tools": "Tools",
    "category_Practical": "Practical",
    "category_Usage": "Services",
    "category_Convert": "Convert & Edit",
    "category_Fun": "Entertainment",
    "category_Games": "Games",
    "category_Account": "Account",
    "category_Groups": "Groups & Channels",
    "category_Private": "Private Chats",
    "category_Users": "Users",
    "category_Media": "Media",
    "category_Other": "Other Plugins",
    "category_Variables": "Variables",
    "match_count": "**{count}** Matches",
    "meta_help": "Browse Installed Plugins, Search Commands And Read Usage Guides.",
    "meta_command": "Open The Interactive Help Center.",
    "meta_plugin": "Show Commands And Usage For A Plugin.",
    "meta_search": "Search Installed Plugins And Their Commands.",
    "meta_categories": "List Help Center Categories.",
    "reply_message": "Message",
    "reply_media": "Media",
    "reply_text": "Text",
    "reply_photo": "Photo",
    "reply_video": "Video",
    "reply_music": "Music",
    "reply_voice": "Voice",
    "all_commands": "⌨️ All Commands",
    "commands_title": "⌨️ COMMAND DIRECTORY · {count} Commands · Page {page}/{total}",
    "search": "🔍 Search",
    "favorites": "⭐ Favorites",
    "stats": "📈 Statistics",
    "fav_add": "⭐ Add To Favorites",
    "fav_del": "💔 Remove Favorite",
    "fav_empty": "No Favorites Yet. Open A Plugin And Tap ⭐.",
    "fav_title": "**֍ Your Favorites**",
    "stats_title": "**֍ Help Statistics**",
    "tip": "**֍ Tip:**",
    "fav_added": "Added To Favorites",
    "fav_removed": "Removed From Favorites",
    "total_plugins": "Plugins",
    "total_commands": "Commands",
    "total_categories": "Categories",
    "biggest": "Largest Categories",
    "inline_none": "No Results",
    "home_title": "TNT SELF · HELP CENTER",
    "welcome": "Welcome",
    "browse": "Browse A Category, Search, Or Open Your Favorites.",
    "categories": "Categories",
    "command_n": "commands",
    "cmd_lookup": "Command Match",
    "choose": "Choose A Plugin:",
    "plugins_word": "plugins",
    "prefix": "Prefix"
}

__NAME__ = "Help"
__INFO__ = {
    "Help": STRINGS["meta_help"],
    "Commands": {
        "{CMD}Help": {"Help": STRINGS["meta_command"]},
        "{CMD}Help <Name>": {"Help": STRINGS["meta_plugin"]},
        "{CMD}Help search <Query>": {"Help": STRINGS["meta_search"]},
        "{CMD}Help stats": {"Help": "Show Plugin/Command Statistics And A Tip."},
        "{CMD}Help favs": {"Help": "Show Your Favorite Plugins (⭐ Inside Plugin Pages)."},
        "{CMD}Help categories": {"Help": STRINGS["meta_categories"]},
    },
}
client.HELP.update({__NAME__: __INFO__})

CATEGORY_SEEDS = {
    "Setting": ["Help", "Panel", "Manage", "Self", "Bot", "Info", "Ping", "Usage", "Privacy", "Login Alert", "Realm", "BackUp",
                "Lists", "Saved Lists", "Save", "Similar"],
    "Manage": ["Quick", "Spector", "White", "Black", "Enemy", "MarkRead", "Online", "Auto", "Love", "Echo", "Foshs",
               "Timer", "Until"],
    "Practical": ["Action", "Copy Action", "Edit Modes", "Anti Forward", "Anti Edit", "Auto Edit", "Smart Edit",
                  "Auto Delete", "Auto Translate", "Get Content", "Reaction", "Repeat", "Replace", "Emoji", "Sign",
                  "Poker", "Delete Msg", "Clean Between"],
    "AI": ["AI Hub", "Summary", "Suggest", "Do Assistant", "AI Gemini", "AI Dream", "AI OVH", "AI OVH Image", "AI OVH Vision", "AI OVH Speech", "AI Pollinations", "AI Pollinations Image", "AI Kilo", "AI Horde", "AI Horde Image", "AI Mlvoca", "AI Groq", "AI Groq Speech", "AI OpenRouter", "AI Mistral", "AI Cohere", "AI Nvidia", "AI SambaNova", "AI ZAI", "AI Cloudflare", "AI Cloudflare Image",
           "AI ChatGPT", "AI Claude", "AI Gemini Pro", "AI Grok", "AI DeepSeek", "AI Perplexity", "AI Skills"],
    "Tools": ["Calculator", "Text Studio", "File Digest", "Link Preview", "Archive", "Translate", "Time", "Convert Date", "Unix Time", "Fake Data", "Fake Location", "FakeMail",
              "Shazam", "Speech", "Ocr", "QrCode", "PDF To Image", "RemoveBg", "Logo",
              "Image Slicer", "Web Shot", "Cover File", "UrlUpload", "Upload Site", "Car Price", "Wallet Check", "Len", "Notes", "Todo", "Encode", "Net Tools", "Url Tools", "Define", "Unit", "Remind", "Watch", "Capsule", "Price Alert",
              "To Text", "Auto Voice", "Translate Voice", "Ledger", "Birthdays", "Prayer Times"],
    "Usage": ["Voice Chat", "TNT TV", "Music", "Youtube", "Instagram", "X Download", "TikTok", "Aparat", "SoundCloud", "Spotify", "Mega", "Github", "iMDb", "Google Search",
              "Google Play", "Football", "News", "Feed", "Market Prices", "Digikala", "Torob", "Pinterest", "Unsplash",
              "Pixabay", "Weather", "Country Info", "Wallpaper"],
    "Convert": ["Quote Sticker", "Export Chat", "Convert Video", "Gif Text", "Convert Photo", "Photo Lab", "Filter Video", "Collage Studio", "Combine Photo",
                "ReSize Photo", "Color Photo", "Flip Photo", "Invert Photo", "Dot Photo", "Round Photo", "Swirl Photo", "Rotater",
                "Trim Video", "Trim Audio", "Edit Duration", "Music Info", "Extract Audio", "Video Shot", "Subtitle", "Dub"],
    "Games": ["Doz", "Chess", "4inARow", "RPS", "Dice Duel", "Reaction Race", "Emojis", "Nim", "Math Race", "Memory Match", "Mines Duel",
              "Pig Dice", "Tug Of War", "Hangman Duel", "Blackjack Duel",
              "Battleship Duel", "Bomb Pass", "Higher Or Lower", "Trivia Quiz", "Esm Famil", "Word Guess", "Hokm", "Mafia", "Coins"],
    "Fun": ["Wrapped", "Wikipedia", "Poem", "Bank Card", "Fake Contact", "Number To Word", "Password"],
    "Account": ["My Info", "Share Me", "Edit Profile", "Set Profile", "Copy Profile", "Random Profile", "Del Profiles", "Clean Profiles",
                "Contact", "Del Contacts", "Name Time", "Bio Time", "Manage Time", "Random Music", "My Stickers",
                "Copy Sticker", "Clean Stickers", "Clean Gifs", "Clean Blocks", "Block Bots", "Left", "Chats Count",
                "Global Search"],
    "Groups": ["Title", "Chat Info", "Stats", "Search", "Ban", "Kick", "Mute", "Get Joins", "Get Lefts",
               "Get Users", "Invite VC", "Slow Mode", "Auto Join", "Auto Leave", "Welcome", "GoodBy", "Comment",
               "Channel Sign", "Guard", "Mirror", "Tag All", "Clean Deleted", "Poll", "Post Queue", "Post Comments"],
    "Private": ["MutePv", "Pv Mute", "LockPv", "Anti Spam", "Filter Pv", "Filter Media Pv", "Media Save", "Timer Save", "Clean Medias",
                "Monshi Pv", "Offline Monshi", "Secretary", "Anti Delete"],
    "Users": ["User Info", "Get Profiles", "Stories", "Common Chats", "User Status", "User Msgs"],
}
CATEGORY_ICONS = {
    "Setting": "⚙️", "Manage": "📊", "Tools": "🛠", "Practical": "🔧", "Usage": "🌐",
    "Convert": "🔄", "Games": "🎮", "Fun": "🎉", "Account": "👤", "Groups": "👥", "Private": "💬",
    "Users": "🙋", "AI": "🤖", "Other": "📦", "Variables": "📋",
}
ALIASES = {
    "UrlUpload": "UUpload", "URL Upload": "UUpload", 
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

def _t(key, **values):
    text = STRINGS.get(key, key)
    return text.format(**values) if values else text

def _category_label(category):
    return _t("category_" + str(category))



TIPS = ["Use .Help Search <word> To Find Any Command Quickly.", "Tap ⭐ Inside A Plugin Page To Pin It To Your Favorites.",
           "Use .SPPreview On A Photo To See Every Filter At Once.", "Use .SFoot PL To Open A League Directly.",
           "Use .SGoldCalc 10 18 To Value 10 Grams Of 18K Gold."]

def _favdb(event):
    account = getattr(event, "user", None) or event.client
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

def _stats_text(categories):
    commands = _command_count()
    lines = [_t("stats_title"), "",
             f"🧩 {_t('total_plugins')}: **{_plugin_count(categories)}**",
             f"⌨️ {_t('total_commands')}: **{commands}**",
             f"🗂 {_t('total_categories')}: **{len(categories)}**", "", f"**{_t('biggest')}**"]
    for category, plugins in sorted(categories.items(), key=lambda item: -len(item[1]))[:6]:
        lines.append(f"{CATEGORY_ICONS.get(category, '📁')} {_category_label(category)}: {len(plugins)}")
    tips = TIPS
    lines += ["", _t("tip") + " " + tips[commands % len(tips)]]
    return "\n".join(lines)


def _pack(buttons, labels, budget=26, maxrow=3):
    """Group buttons into rows by label length: short names share a row, long names get their own."""
    rows, row, width = [], [], 0
    for button, label in zip(buttons, labels):
        size = len(label) + 3
        if row and (width + size > budget or len(row) >= maxrow):
            rows.append(row)
            row, width = [], 0
        row.append(button)
        width += size
    if row:
        rows.append(row)
    return rows

def _list_buttons(plugins, categories, back="Help"):
    rows = _pack([Button.inline(f"• {name} •", data=f"GetHelp:{name}:{_category_for(name, categories)}:1") for name in plugins],
                 [f"• {name} •" for name in plugins], budget=44)
    rows.append([Button.inline(_t("home_button"), data="Help"), Button.inline(_t("close"), data="CloseHelp")])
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
            actual = by_norm.get(_norm(seed)) or by_norm.get(_norm(target))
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

def _meta(info, key):
    return str(info.get(key) or "")

def _localized(value):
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

def _one_line(info, limit=58):
    text = _meta(info, "Help") if isinstance(info, dict) else ""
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
    account = getattr(event, "user", None)
    me = getattr(account, "me", None) or getattr(event.client, "me", None)
    mention = client.functions.mention(me) if me else "—"
    deco, line = _theme(event)
    lines = [_card(event, _t("home_title")), "",
             f"**֍ {_t('welcome')}:** {mention}",
             f"**֍ {_t('total_plugins')}:** {_plugin_count(categories)}   ⌨️ **{_t('total_commands')}:** {_command_count()}",
             f"**֍ {_t('total_categories')}:** {len(categories)}   🔑 **{_t('prefix')}:** `{client.CMD}`",
             "", line, _t("browse")]
    return "\n".join(lines)

def _home_buttons(event, categories):
    entries = []
    for category, plugins in categories.items():
        text = f"{CATEGORY_ICONS.get(category, '📁')} {_category_label(category)} · {len(plugins)}"
        entries.append((text, Button.inline(text, data=f"GetCategory:{category}:1")))
    entries.sort(key=lambda item: len(item[0]))
    rows = _pack([b for _, b in entries], [t for t, _ in entries], budget=46)
    close = _t("close")
    rows.append([Button.inline(_t("all_commands"), data="GetCommands:1")])
    rows.append([Button.switch_inline(_t("search"), query="HelpSearch ", same_peer=True),
                 Button.inline(_t("favorites"), data="HelpFavs")])
    rows.append([Button.inline(_t("stats"), data="HelpStats")])
    rows.append([Button.inline(close, data="CloseHelp")])
    return rows

def _plugin_page(plugin, categories, page=1, event=None, tmap=None):
    def X(value):
        value = str(value or "")
        return tmap.get(value, value) if (tmap is not None and value) else value

    info = client.HELP.get(plugin)
    if not isinstance(info, dict):
        return _t("plugin_missing"), 1, 1
    category = _category_for(plugin, categories)
    label = _category_label(category)
    commands = list((info.get("Commands") or {}).items())
    total = max(1, math.ceil(len(commands) / COMMANDS_PER_PAGE))
    page = max(1, min(int(page), total))
    chunk = commands[(page - 1) * COMMANDS_PER_PAGE:page * COMMANDS_PER_PAGE]
    base = (page - 1) * COMMANDS_PER_PAGE
    divider = "⊱┈──────╌ ❈ ╌──────┈⊰"
    header = _card(event, plugin) if event is not None else f"**{plugin}**"
    lines = [header, f"{_t('breadcrumb')}  ›  {CATEGORY_ICONS.get(category, '🔹')} {label}  ›  {plugin}", divider,
             "💠 " + X(_meta(info, "Help")), f"⌨️ {len(commands)} {_t('command_n')}  ·  📄 {page}/{total}", divider]
    if not commands:
        lines.append(_t("no_commands"))
    for offset, (command, details) in enumerate(chunk, 1):
        index = base + offset
        command = str(command).replace("{CMD}", client.CMD)
        lines.append(f"\n**{index}.** `{command}`")
        if not isinstance(details, dict):
            if details:
                lines.append("   ┗ " + X(_localized(details)))
            continue
        description = _meta(details, "Help")
        if description:
            lines.append("   ┗ 💬 " + X(description))
        for name, desc in (details.get("Input") or {}).items():
            lines.append("   ┗ ✏️ " + str(name) + " → " + X(_localized(desc)))
        getid = details.get("Getid")
        if getid:
            getid_text = getid
            lines.append("   ┗ 🆔 " + str(getid_text or _t("getid_fallback")))
        reply = details.get("Reply")
        if reply:
            values = [_t("reply_" + str(item).lower()) for item in reply]
            lines.append("   ┗ ↩️ " + _t("reply_prefix") + " / ".join(values))
        variables = details.get("Vars")
        if variables:
            shown = list(map(str, variables))
            more = f" … (+{len(shown) - 40})" if len(shown) > 40 else ""
            lines.append("   ┗ 📍 " + _t("variables_prefix") + " · ".join(shown[:40]) + more)
        note = details.get("Note")
        if note:
            note_text = note
            lines.append("   ┗ 📝 " + X(note_text or _t("note_fallback")))
    lines.append("\n" + divider)
    return "\n".join(str(line) for line in lines if line is not None)[:3900], page, total

def _plugin_text(plugin, categories):
    return _plugin_page(plugin, categories)[0]

def _plugin_buttons(event, plugin, category, return_page, page, total, translated=False):
    favs = _favorites(event)
    is_fav = plugin in favs
    rows = []
    if total > 1:
        nav = []
        route = "GetHelpTr" if translated else "GetHelpPage"
        if page > 1:
            nav.append(Button.inline(_t("previous"), data=f"{route}:{plugin}:{category}:{return_page}:{page - 1}"))
        nav.append(Button.inline(f"📄 {page}/{total}", data="HelpEmpty"))
        if page < total:
            nav.append(Button.inline(_t("next"), data=f"{route}:{plugin}:{category}:{return_page}:{page + 1}"))
        rows.append(nav)
    if translated:
        rows.append([Button.inline("🔤 English", data=f"GetHelpPage:{plugin}:{category}:{return_page}:{page}")])
    else:
        rows.append([Button.inline("🌐 Translate To Persian", data=f"GetHelpTr:{plugin}:{category}:{return_page}:{page}")])
    rows.append([Button.inline(_t("fav_del" if is_fav else "fav_add"), data=f"HelpFav:{plugin}:{category}:{return_page}")])
    rows.append([Button.inline(_t("back_button"), data=f"GetCategory:{category}:{return_page}"),
                 Button.inline(_t("home_button"), data="Help")])
    rows.append([Button.inline(_t("close"), data="CloseHelp")])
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

def _search_text(query, matches):
    query = query[:240]
    title = _t("search_title")
    prompt = _t("search_empty")
    return f"{title}\n\n{query}\n\n" + _t("match_count", count=len(matches)) if matches else f"{title}\n\n{prompt}"

def _article(title, text, buttons=None, description=None):
    from TNTSelf.compat import markup
    return InlineQueryResultArticle(
        title=title, description=description,
        input_message_content=InputTextMessageContent(text),
        reply_markup=markup(buttons),
    )


@client.Command(command=r"Help(?:\s+(.*))?")
async def help(event):
    query = (event.pattern_match.group(1) or "").strip()
    if query:
        if query.casefold() in ("stats", "statistics"):
            return await event.edit(_stats_text(_category_data()))
        if query.casefold() in ("favs", "favorites", "fav"):
            favs = _favorites(event)
            return await event.edit(_t("fav_title") + "\n\n" + ("\n".join(f"• **{n}**" for n in favs) if favs else _t("fav_empty")))
        if query.casefold() == "categories":
            categories = _category_data()
            rows = [_t("categories_title"), ""]
            for category, plugins in categories.items():
                label = _category_label(category)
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
            return await event.edit(_plugin_text(exact, categories))
        owners = _find_by_command(query)
        if owners:
            categories = _category_data()
            if len(owners) == 1:
                return await event.edit(_plugin_text(owners[0], categories))
            return await event.edit(themed(_t("cmd_lookup") + ": " + ", ".join(f"`{n}`" for n in owners)))
        matches = _search(query)
        if not matches:
            return await event.edit(_t("search_no_result_en", query=query))
        categories = _category_data()
        buttons = []
        for plugin in matches:
            category = _category_for(plugin, categories)
            buttons.append([Button.inline(f"• {plugin} •", data=f"GetHelp:{plugin}:{category}:1")])
        buttons.append([Button.inline(_t("close"), data="CloseHelp")])
        await event.edit(_search_text(query, matches), buttons=buttons)
        return
    await event.edit(_t("wait"))
    try:
        result = await event.client.get_inline_bot_results(client.bot.me.username, "Help")
        if not result or not result.results:
            return await event.edit(_t("unavailable"))
        await event.client.send_inline_bot_result(event.chat_id, result.query_id, result.results[0].id)
        await event.delete()
    except Exception as exc:
        await event.edit(_t("open_error") + str(exc)[:160])

@client.Inline(pattern=r"^Help$")
async def inlinehelp(event):
    categories = _category_data()
    await event.answer([_article("TNT SELF · Help Center", _home_text(event, categories), _home_buttons(event, categories))], cache_time=0)

@client.Callback(data=r"^Help$")
async def callhelp(event):
    categories = _category_data()
    await event.edit(text=_home_text(event, categories), buttons=_home_buttons(event, categories))

@client.Callback(data=r"GetCategory:([^:]+):(\d+)")
async def getcategory(event):
    category = event.data_match.group(1)
    page = int(event.data_match.group(2))
    categories = _category_data()
    if category not in categories:
        return await event.answer(_t("category_missing"), show_alert=True)
    plugins, page, total = _paginate(categories[category], page)
    label = _category_label(category)
    rows_text = [f"• **{name}** — {_one_line(client.HELP.get(name))}" for name in plugins]
    title = (_card(event, f"{CATEGORY_ICONS.get(category, '📚')} {label}") + f"\n\n🧩 {len(categories[category])} {_t('plugins_word')}  ·  📄 {page}/{total}\n\n"
             + "\n".join(rows_text))
    prompt = _t("choose")
    by_length = sorted(plugins, key=len)
    buttons = _pack([Button.inline(f"• {name} •", data=f"GetHelp:{name}:{category}:{page}") for name in by_length],
                    [f"• {name} •" for name in by_length], budget=44)
    nav = []
    if page > 1:
        nav.append(Button.inline(_t("previous"), data=f"GetCategory:{category}:{page-1}"))
    nav.append(Button.inline(f"📄 {page}/{total}", data="HelpEmpty"))
    if page < total:
        nav.append(Button.inline(_t("next"), data=f"GetCategory:{category}:{page+1}"))
    if nav:
        buttons.append(nav)
    buttons.append([Button.inline(_t("back_button"), data="Help"),
                    Button.inline(_t("close"), data="CloseHelp")])
    await event.edit(text=title + "\n" + prompt, buttons=buttons)

@client.Callback(data=r"^GetHelp:([^:]+):([^:]+):(\d+)$")
async def getplugin(event):
    plugin = event.data_match.group(1)
    category = event.data_match.group(2)
    return_page = int(event.data_match.group(3))
    categories = _category_data()
    if plugin not in client.HELP:
        return await event.answer(_t("plugin_help_missing"), show_alert=True)
    text, page, total = _plugin_page(plugin, categories, 1, event)
    await event.edit(text=themed(text), buttons=_plugin_buttons(event, plugin, category, return_page, page, total))

@client.Callback(data=r"^GetHelpPage:([^:]+):([^:]+):(\d+):(\d+)$")
async def getplugin_page(event):
    plugin = event.data_match.group(1)
    category = event.data_match.group(2)
    return_page = int(event.data_match.group(3))
    number = int(event.data_match.group(4))
    if plugin not in client.HELP:
        return await event.answer(_t("plugin_help_missing"), show_alert=True)
    text, page, total = _plugin_page(plugin, _category_data(), number, event)
    await event.edit(text=themed(text), buttons=_plugin_buttons(event, plugin, category, return_page, page, total))

_TR_CACHE = {}


class _Collect(dict):
    def get(self, key, default=None):
        self[key] = None
        return default


async def _translate_texts(texts):
    todo = [t for t in texts if t not in _TR_CACHE]
    gate = asyncio.Semaphore(5)

    async def one(text):
        async with gate:
            try:
                out, _ = await client.functions.tr_translate(text, "fa", "en")
                _TR_CACHE[text] = (out or "").strip() or text
            except Exception:
                _TR_CACHE[text] = text

    await asyncio.gather(*(one(t) for t in todo))
    return {t: _TR_CACHE.get(t, t) for t in texts}


@client.Callback(data=r"^GetHelpTr:([^:]+):([^:]+):(\d+):(\d+)$")
async def getplugin_translated(event):
    plugin = event.data_match.group(1)
    category = event.data_match.group(2)
    return_page = int(event.data_match.group(3))
    number = int(event.data_match.group(4))
    if plugin not in client.HELP:
        return await event.answer(_t("plugin_help_missing"), show_alert=True)
    categories = _category_data()
    try:
        await event.answer("⏳ ...")
    except Exception:
        pass
    collector = _Collect()
    _plugin_page(plugin, categories, number, event, collector)
    tmap = await _translate_texts(list(collector))
    text, page, total = _plugin_page(plugin, categories, number, event, tmap)
    await event.edit(text=themed(text), buttons=_plugin_buttons(event, plugin, category, return_page, page, total, translated=True))

@client.Callback(data=r"^GetCommands:(\d+)$")
async def get_all_commands(event):
    page = max(1, int(event.data_match.group(1)))
    commands = sorted(_all_commands(), key=lambda item: (item[0].casefold(), item[1].casefold()))
    size = 12
    total = max(1, math.ceil(len(commands) / size))
    page = min(page, total)
    current = commands[(page - 1) * size:page * size]
    lines = [_t("commands_title", count=len(commands), page=page, total=total), ""]
    buttons = []
    for plugin, command, details in current:
        description = _meta(details, "Help") if isinstance(details, dict) else ""
        lines.append("• `" + command + "`")
        if description:
            lines.append("  └ " + description[:100])
        category = _category_for(plugin)
        buttons.append(Button.inline(plugin[:30], data=f"GetHelp:{plugin}:{category}:1"))
    rows = [buttons[i:i + 3] for i in range(0, len(buttons), 3)]
    nav = []
    if page > 1:
        nav.append(Button.inline(_t("previous"), data=f"GetCommands:{page-1}"))
    nav.append(Button.inline(f"{page}/{total}", data="HelpEmpty"))
    if page < total:
        nav.append(Button.inline(_t("next"), data=f"GetCommands:{page+1}"))
    rows.append(nav)
    rows.append([Button.inline(_t("home_button"), data="Help"),
                 Button.inline(_t("close"), data="CloseHelp")])
    await event.edit(text=themed("\n".join(lines)[:3900]), buttons=rows)

@client.Callback(data=r"^HelpEmpty$")
async def help_empty(event):
    await event.answer()

@client.Callback(data=r"^CloseHelp$")
async def closehelp(event):
    await event.edit(_t("closed"))


@client.Inline(pattern=r"HelpSearch(?:\s+(.*))?")
async def inline_help_search(event):
    query = (event.pattern_match.group(1) or "").strip()
    categories = _category_data()
    matches = _search(query, 20) if query else sorted(client.HELP, key=str.casefold)[:20]
    results = []
    for index, plugin in enumerate(matches):
        info = client.HELP.get(plugin) or {}
        text = _plugin_text(plugin, categories)
        results.append(_article(plugin, text, [[Button.inline(_t("home_button"), data="Help")]],
                                description=_meta(info, "Help")[:90]))
    if not results:
        results.append(_article(_t("inline_none"), _t("inline_none")))
    await event.answer(results, cache_time=0)

@client.Callback(data=r"^HelpFavs$")
async def help_favorites(event):
    favs = _favorites(event)
    text = _t("fav_title") + ("" if favs else "\n\n" + _t("fav_empty"))
    await event.edit(text=text, buttons=_list_buttons(favs, _category_data()))

@client.Callback(data=r"^HelpStats$")
async def help_stats(event):
    await event.edit(text=_stats_text(_category_data()), buttons=[[Button.inline(_t("home_button"), data="Help"),
                                                                           Button.inline(_t("close"), data="CloseHelp")]])

@client.Callback(data=r"^HelpFav:([^:]+):([^:]+):(\d+)$")
async def help_toggle_favorite(event):
    plugin = event.data_match.group(1)
    favs = _favorites(event)
    if plugin in favs:
        favs.remove(plugin)
        note = _t("fav_removed")
    else:
        favs.append(plugin)
        note = _t("fav_added")
    _set_favorites(event, favs)
    await event.answer(note)
    category = event.data_match.group(2)
    page = event.data_match.group(3)
    text, number, total = _plugin_page(plugin, _category_data(), 1, event)
    await event.edit(text=themed(text), buttons=_plugin_buttons(event, plugin, category, int(page), number, total))
