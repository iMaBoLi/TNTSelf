from TNTSelf import client
from telethon import Button
from .Variebels import VARIEBELS
from TNTSelf.functions.i18n import get_language
import re
import math
from difflib import get_close_matches

__NAME__ = "Help"
__INFO__ = {
    "Help": "Explore Self commands, tools and settings.",
    "Help_fa": "راهنمای کامل دستورها، ابزارها و تنظیمات سلف‌بات.",
    "Commands": {
        "{CMD}Help": {"Help": "Open the interactive Help Center.", "Help_fa": "باز کردن مرکز راهنمای تعاملی."},
        "{CMD}Help <Name>": {"Help": "Show commands and usage for a plugin.", "Help_fa": "نمایش دستورها و روش استفاده از یک پلاگین."},
        "{CMD}Help search <Query>": {"Help": "Search plugins and commands.", "Help_fa": "جستجو میان پلاگین‌ها و دستورها."},
        "{CMD}Help categories": {"Help": "List all Help Center categories.", "Help_fa": "نمایش دسته‌بندی‌های راهنما."},
    },
}
client.HELP.update({__NAME__: __INFO__})

CATEGORYS = {
    "Setting": [["Help", "Panel"], ["Self", "Bot"], ["Ping", "Info", "Usage"], ["Lists", "Manage"], ["Realm", "BackUp"], ["Save", "Similar", "Privacy"], ["Health"]],
    "Manage": [["Quick"], ["Spector"], ["Calculator"], ["White", "Black"], ["MarkRead"], ["Monshi", "Monshi Pv", "Offline Monshi"], ["Enemy", "Foshs"], ["Auto", "Love", "Echo"], ["Timer", "Until"]],
    "Tools": [["Text Studio", "File Digest", "Link Preview"], ["Unzip", "Translate", "Time"], ["Gemini", "Shazam"], ["Currency Price", "Crypto Price"], ["Gold Price", "Coin Price"], ["PDF To Image", "QrCode", "Upload Site", "UrlUpload"], ["SpeechText", "RemoveBg", "Ocr"], ["Logo"], ["Image Slicer", "Screen Shot"], ["Ai Image"], ["Weather", "Country Info"], ["Digikala"], ["Pinterest", "Unsplash", "Pixabay"]],
    "Practical": [["Action", "Copy Action"], ["Edit Modes"], ["Anti Forward", "Anti Edit", "Auto Edit"], ["Smart Edit"], ["Auto Delete", "Auto Translate"], ["Get Content"], ["Reaction", "Repeat", "Replace"], ["Emoji", "Poker"]],
    "Usage": [["Youtube", "Instagram", "Github"], ["Aparat", "iMDb"], ["SoundCloud", "Spotify"], ["Google Search", "Google Play"], ["Football", "News"], ["Trim Video", "Trim Audio", "Video Shot"], ["Extract Audio"], ["Edit Duration", "Music Info"], ["Tron Checker", "Rotater", "Convert Date"], ["Cover File"]],
    "Convert": [["Convert Video", "Convert Photo"], ["Filter Photo", "Filter Video"], ["Collage Photo", "Combine Photo"], ["ReSize Photo"], ["Bw Photo", "Invert Photo", "Color Photo"], ["Flip Photo", "Round Photo", "Swirl Photo"], ["Instagram Filter"]],
    "Funs": [["Bank Card", "Wikipedia"], ["Poem"], ["FakeMail", "Password"], ["Number To Word"], ["Sign", "Copy Sticker"], ["Len", "Contact", "Emojis"], ["Fake Contact"]],
    "Account": [["My Info", "Share Me"], ["Edit Profile", "Set Profile"], ["Random Music"], ["Clean Blocks"], ["Name Time", "Bio Time"], ["My Stickers"], ["Left", "Chats Count"], ["Del Profiles", "Clean Profiles"], ["Add Contacts", "Del Contacts"], ["Clean Gifs", "Clean Stickers"], ["Global Search", "Online"]],
    "Groups": [["Chat Info"], ["Ban", "Kick", "Mute"], ["Get Joins", "Get Lefts"], ["Get Users"], ["Chat Stories", "Invite VC"], ["Stats", "Search"], ["Delete Msg", "Clean Between"], ["Welcome", "GoodBy", "Comment"], ["Slow Mode"], ["Auto Join", "Auto Leave"], ["Channel Sign"]],
    "Pv": [["MutePv", "LockPv"], ["Anti Spam"], ["Media Save", "Timer Save"], ["Clean Medias"], ["Filter Pv"], ["Pv Mute"]],
    "Users": [["User Info"], ["Get Profiles", "Get Stories"], ["Copy Profile"]],
    "Games": [["Doz"], ["4inARow"], ["Chess"]],
}
CATEGORYS["Variebels"] = list(client.functions.chunks(list(VARIEBELS.keys()), 2))
CATEGORY_FA = {"Setting":"تنظیمات","Manage":"مدیریت","Tools":"ابزارها","Practical":"کاربردی","Usage":"سرویس‌ها","Convert":"تبدیل","Funs":"سرگرمی","Account":"حساب کاربری","Groups":"گروه‌ها","Pv":"گفت‌وگوی خصوصی","Users":"کاربران","Games":"بازی‌ها","Variebels":"متغیرها"}
CEMOJIS = {"Setting":"⚙️","Manage":"📊","Tools":"🛠","Practical":"🔧","Usage":"📱","Convert":"🔄","Funs":"🎉","Account":"👤","Groups":"👥","Pv":"💬","Users":"🙋","Games":"🎮","Variebels":"📋"}
PAGE_SIZE = 6

_WORDS_FA = {
    "Help":"راهنما","Self":"سلف‌بات","Commands":"دستورها","Panel":"پنل","Ping":"پینگ","Uptime":"مدت فعالیت",
    "Time":"زمان","Date":"تاریخ","Info":"اطلاعات","User":"کاربر","Users":"کاربران","Chat":"گفت‌وگو",
    "Chats":"گفت‌وگوها","Message":"پیام","Messages":"پیام‌ها","Photo":"تصویر","Video":"ویدئو","Audio":"صدا",
    "File":"فایل","Files":"فایل‌ها","Link":"لینک","Links":"لینک‌ها","From":"از","For":"برای","On":"در",
    "And":"و","With":"با","Your":"شما","All":"همه","Random":"تصادفی","Settings":"تنظیمات","Setting":"تنظیم",
    "Mode":"حالت","List":"فهرست","Search":"جستجو","Download":"دانلود","Upload":"آپلود","Convert":"تبدیل",
    "Translate":"ترجمه","Edit":"ویرایش","Delete":"حذف","Add":"افزودن","Remove":"حذف","Get":"دریافت",
    "Set":"تنظیم","Create":"ساخت","Send":"ارسال","Save":"ذخیره","Manage":"مدیریت","Check":"بررسی",
    "Play":"پخش","Stop":"توقف","Start":"شروع","Information":"اطلاعات","Telegram":"تلگرام","Bot":"ربات",
    "Account":"حساب","Profile":"پروفایل","Group":"گروه","Channel":"کانال","Instagram":"اینستاگرام",
    "Youtube":"یوتیوب","Movie":"فیلم","Movies":"فیلم‌ها","Site":"سایت","Website":"وب‌سایت","Image":"تصویر",
    "Sticker":"استیکر","Text":"متن","Pv":"خصوصی","To":"برای"
}

def _fa_sentence(value):
    value = str(value or "")
    exact = {
        "To Check Ping And Uptime!":"برای بررسی پینگ و مدت فعالیت سلف‌بات.",
        "To Get Ping And Uptime":"دریافت پینگ و مدت فعالیت سلف‌بات.",
        "To Get Help About Self Commands!":"مشاهده راهنمای دستورهای سلف‌بات.",
        "To Get Help Panel":"باز کردن پنل راهنما.",
        "To Search Movies On iMDb Site!":"جستجوی فیلم و سریال در پایگاه IMDb.",
        "To Download A File From Direct Link And Send It With Custom Name!":"دانلود فایل از لینک مستقیم و ارسال با نام دلخواه.",
        "To Take ScreenShots From Sites!":"گرفتن اسکرین‌شات باکیفیت از وب‌سایت‌ها."
    }
    if value in exact:
        return exact[value]
    for src, dst in (("To Get ","دریافت "),("To Set ","تنظیم "),("To Add ","افزودن "),("To Del ","حذف "),
                     ("To Delete ","حذف "),("To Search ","جستجوی "),("To Download ","دانلود "),
                     ("To Upload ","آپلود "),("To Convert ","تبدیل "),("To Send ","ارسال "),
                     ("To Edit ","ویرایش "),("To Check ","بررسی "),("To Manage ","مدیریت "),
                     ("To Create ","ساخت "),("To Clean ","پاک‌سازی "),("To Remove ","حذف ")):
        if value.startswith(src):
            value = dst + value[len(src):]
            break
    for word in sorted(_WORDS_FA, key=len, reverse=True):
        value = re.sub(r"(?<![A-Za-z])" + re.escape(word) + r"(?![A-Za-z])", _WORDS_FA[word], value, flags=re.I)
    return value

def _meta(info, key, language):
    fa = info.get(key + "_fa")
    if not fa and isinstance(info.get("fa"), dict):
        fa = info["fa"].get(key)
    en = info.get(key) or ""
    if isinstance(en, dict):
        fa = fa or en.get("fa")
        en = en.get("en") or ""
    if language == "fa":
        fa = fa or (_fa_sentence(en) if en else "")
        return "🇮🇷 " + fa + ("\n🇬🇧 " + en if en and fa != en else "")
    return en


def _bilingual(value, language):
    if isinstance(value, dict):
        en = str(value.get("en") or "")
        fa = str(value.get("fa") or _fa_sentence(en))
    else:
        en = str(value or "")
        fa = _fa_sentence(en)
    if language == "fa":
        return "🇮🇷 " + fa + ("\n🇬🇧 " + en if en and fa != en else "")
    return en

def all_plugin_names():
    return [name for groups in CATEGORYS.values() for row in groups for name in row]

def total_plugins_count():
    return sum(1 for name in all_plugin_names() if name in client.HELP)

def total_categories_count():
    return sum(1 for groups in CATEGORYS.values() if any(name in client.HELP for row in groups for name in row))

def total_commands_count():
    return sum(len(info.get("Commands", {})) for info in client.HELP.values() if isinstance(info, dict))

def search_category(plugin):
    for category, groups in CATEGORYS.items():
        if any(plugin in row for row in groups):
            return category
    return None

def paginate_rows(rows, page):
    total = max(1, math.ceil(len(rows) / PAGE_SIZE))
    page = max(1, min(int(page), total))
    start = (page - 1) * PAGE_SIZE
    return rows[start:start + PAGE_SIZE], page, total

def gethelp(plugin, language="en"):
    info = client.HELP.get(plugin)
    if not info:
        return "راهنمای این پلاگین در دسترس نیست." if language == "fa" else "Help for this plugin is unavailable."
    category = search_category(plugin) or "Setting"
    cat = CATEGORY_FA.get(category, category) if language == "fa" else category
    lines = [f"{CEMOJIS.get(category, '🔹')} **{plugin}**",
             ("⌂ مرکز راهنما" if language == "fa" else "⌂ Help Center") + "  ›  " + cat + "  ›  " + plugin,
             "⊱┈──────╌ ❈ ╌──────┈⊰", _meta(info, "Help", language),
             "⊱┈──────╌ ❈ ╌──────┈⊰"]
    commands = info.get("Commands", {})
    for i, (command, details) in enumerate(commands.items(), 1):
        command_text = command.replace("{CMD}", client.CMD)
        lines.append("\n**" + str(i) + ".** " + command_text)
        if not isinstance(details, dict):
            continue
        description = _meta(details, "Help", language)
        if description:
            lines.append("   ┗ 💬 " + description)
        for name, desc in (details.get("Input") or {}).items():
            lines.append("   ┗ ✏️ " + name + " → " + _bilingual(desc, language))
        if details.get("Getid"):
            lines.append("   ┗ 🆔 " + _bilingual(details.get("Getid_fa") or details["Getid"], language))
        if details.get("Reply"):
            label = "پاسخ به" if language == "fa" else "Reply to"
            lines.append("   ┗ ↩️ " + label + ": " + " / ".join(str(x) for x in details["Reply"]))
        if details.get("Vars"):
            label = "متغیرها" if language == "fa" else "Variables"
            lines.append("   ┗ 📍 " + label + ": " + " · ".join(str(x) for x in details["Vars"]))
        if details.get("Note"):
            lines.append("   ┗ 📝 " + _bilingual(details.get("Note_fa") or details["Note"], language))
        if i < len(commands):
            lines.append("┈┄─ · ─┄┈")
    lines.append("\n⊱┈──────╌ ❈ ╌──────┈⊰")
    return "\n".join(lines)

def find_exact(query):
    query = query.strip().split(" ")[0].lower()
    for plugin, info in client.HELP.items():
        if query == plugin.replace(" ", "").lower():
            return plugin
        for command in info.get("Commands", {}):
            if query in command.split(" ")[0].lower():
                return plugin
    return None

def find_similar(query, limit=8):
    query = query.strip().lower()
    if not query:
        return []
    names = list(client.HELP)
    found = [name for name in names if query in name.lower() or name.lower() in query
             or any(query in cmd.lower() for cmd in client.HELP[name].get("Commands", {}))]
    return (found or get_close_matches(query, names, n=limit, cutoff=0.35))[:limit]

def category_summary(language="en"):
    title = "🗂 **دسته‌بندی‌های راهنما**" if language == "fa" else "🗂 **HELP CATEGORIES**"
    rows = []
    for category, groups in CATEGORYS.items():
        count = sum(1 for row in groups for name in row if name in client.HELP)
        if count:
            label = CATEGORY_FA.get(category, category) if language == "fa" else category
            rows.append(f"{CEMOJIS.get(category, '📁')} **{label}:** {count}")
    return title + "\n\n" + "\n".join(rows)

def search_results(query, language="en", close_callback="CloseHelp"):
    matches = find_similar(query)
    if not matches:
        return None, []
    buttons = []
    for name in matches:
        category = search_category(name) or "Setting"
        buttons.append([Button.inline("• " + name + " •", data=f"GetHelp:{name}:{category}:1", color="blue")])
    buttons.append([Button.inline("بستن" if language == "fa" else "Close", data=close_callback, color="red")])
    heading = "🔎 **نتایج جستجو**" if language == "fa" else "🔎 **SEARCH RESULTS**"
    return heading + "\n\n" + query + "\n" + str(len(matches)) + " results", buttons

def main_menu_text(language="en", mention=""):
    if language == "fa":
        return f"🌌 **مرکز راهنمای TNT SELF**\n\n👤 {mention}\n📦 **{total_plugins_count()}** پلاگین  ·  🗂 **{total_categories_count()}** دسته  ·  ⌨️ **{total_commands_count()}** دستور\n\n✨ برای شروع یک دسته را انتخاب کنید:"
    return f"🌌 **TNT SELF ・ HELP CENTER**\n\n👤 {mention}\n📦 **{total_plugins_count()}** Plugins ・ 🗂 **{total_categories_count()}** Categories ・ ⌨️ **{total_commands_count()}** Commands\n\n✨ Choose a category below to explore:"

def main_menu_buttons(language="en", category_prefix="GetCategory", close_callback="CloseHelp"):
    buttons = []
    for category, groups in CATEGORYS.items():
        count = sum(1 for row in groups for name in row if name in client.HELP)
        if not count:
            continue
        label = CATEGORY_FA.get(category, category) if language == "fa" else category
        buttons.append(Button.inline(f"{CEMOJIS[category]} {label} ({count})", data=f"{category_prefix}:{category}:1", color="blue"))
    buttons = client.functions.chunker(buttons, [2, 1])
    buttons.append([Button.inline("بستن" if language == "fa" else client.STRINGS["inline"]["Close"], data="CloseHelp", color="red")])
    return buttons

def category_buttons(category, page, language="en", prefix="GetHelp"):
    rows, page, total = paginate_rows(CATEGORYS.get(category, []), page)
    buttons = []
    for row in rows:
        current = [Button.inline("• " + name + " •", data=f"{prefix}:{name}:{category}:{page}" if prefix == "GetHelp" else f"{prefix}:{name}:{category}", color="blue") for name in row if name in client.HELP]
        if current:
            buttons.append(current)
    nav = []
    if total > 1:
        if page > 1:
            nav.append(Button.inline("◀️ قبلی" if language == "fa" else "◀️ Prev", data=(f"GetCategory:{category}:{page-1}" if prefix == "GetHelp" else f"UsersGetCategory:{category}:{page-1}")))
        nav.append(Button.inline(f"📄 {page}/{total}", data=("Empty" if prefix == "GetHelp" else "UsersHelpEmpty")))
        if page < total:
            nav.append(Button.inline("بعدی ▶️" if language == "fa" else "Next ▶️", data=(f"GetCategory:{category}:{page+1}" if prefix == "GetHelp" else f"UsersGetCategory:{category}:{page+1}")))
    if nav:
        buttons.append(nav)
    return buttons, page, total

def _self_language(event):
    return get_language("self", account_db=getattr(event.client, "DB", None), global_db=client.DB)

@client.Command(command="Help ?(.*)?")
async def help(event):
    language = _self_language(event)
    await event.edit(client.STRINGS["wait"])
    query = (event.pattern_match.group(1) or "").strip()
    if query:
        if query.lower() == "categories":
            return await event.edit(category_summary(language))
        if query.lower().startswith("search "):
            result, buttons = search_results(query[7:].strip(), language)
            return await event.edit(result or ("چیزی پیدا نشد." if language == "fa" else "No results found."), buttons=buttons or None)
        plugin = find_exact(query)
        if plugin:
            return await event.edit(gethelp(plugin, language))
        matches = find_similar(query)
        if not matches:
            return await event.edit(("پلاگین پیدا نشد: " if language == "fa" else "Plugin not found: ") + query)
        buttons = []
        for name in matches:
            category = search_category(name) or "Setting"
            buttons.append([Button.inline("• " + name + " •", data=f"GetHelp:{name}:{category}:1")])
        return await event.edit(("موارد مشابه:" if language == "fa" else "Similar plugins:") + "\n" + query, buttons=buttons)
    result = await event.client.inline_query(client.bot.me.username, "Help")
    await result[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="Help")
async def inlinehelp(event):
    language = _self_language(event)
    text = main_menu_text(language, client.functions.mention(event.client.user.me))
    await event.answer([event.builder.article("TNT Self · Help Center", text=text, buttons=main_menu_buttons(language))])

@client.Callback(data=r"Help")
async def callhelp(event):
    language = _self_language(event)
    text = main_menu_text(language, client.functions.mention(event.client.user.me))
    await event.edit(text=text, buttons=main_menu_buttons(language))

@client.Callback(data=r"GetCategory\:([^\:]+)\:(\d+)")
async def getcategory(event):
    language = _self_language(event)
    category = event.data_match.group(1).decode("utf-8")
    page = int(event.data_match.group(2).decode("utf-8"))
    if category not in CATEGORYS:
        return await event.answer("دسته‌بندی پیدا نشد." if language == "fa" else "Category not found.", alert=True)
    buttons, page, total = category_buttons(category, page, language)
    label = CATEGORY_FA.get(category, category) if language == "fa" else category
    text = f"📚 **{label}**\n\n📍 {page}/{total}\n\n" + ("یک پلاگین را انتخاب کنید:" if language == "fa" else "Select a plugin:")
    buttons.append([Button.inline("↩️ بازگشت" if language == "fa" else "↩️ Back", data="Help"),
                    Button.inline("✖️ بستن" if language == "fa" else "✖️ Close", data="CloseHelp")])
    await event.edit(text=text, buttons=buttons)

@client.Callback(data=r"GetHelp\:([^\:]+)\:([^\:]+)\:(\d+)")
async def getplugin(event):
    language = _self_language(event)
    plugin = event.data_match.group(1).decode("utf-8")
    category = event.data_match.group(2).decode("utf-8")
    if plugin not in client.HELP:
        return await event.answer("راهنمای پلاگین پیدا نشد." if language == "fa" else "Plugin help not found.", alert=True)
    buttons = [[Button.inline("↩️ بازگشت" if language == "fa" else "↩️ Back", data=f"GetCategory:{category}:1"),
                Button.inline("🏠 خانه" if language == "fa" else "🏠 Home", data="Help")],
               [Button.inline("✖️ بستن" if language == "fa" else "✖️ Close", data="CloseHelp")]]
    await event.edit(text=gethelp(plugin, language), buttons=buttons)

@client.Callback(data=r"CloseHelp")
async def closehelp(event):
    language = _self_language(event)
    await event.edit("👋 **مرکز راهنما بسته شد؛ هر زمان خواستی برگرد!**" if language == "fa" else "👋 **Help Center closed — see you soon!**")


@client.Callback(data="Empty")
async def help_empty(event):
    await event.answer()
