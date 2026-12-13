from __future__ import annotations

from datetime import datetime
from telethon import Button
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Panel"
__INFO__ = {
    "Help": "Open the interactive control center to manage Self modes, automation, filters and appearance.",
    "Help_fa": "مرکز کنترل تعاملی برای مدیریت حالت‌های سلف، خودکارسازی، فیلترها و ظاهر پنل.",
    "Commands": {
        "{CMD}Panel": {"Help": "Open the control panel in the current chat.", "Help_fa": "باز کردن پنل در همین گفتگو."},
        "{CMD}PanelPv": {"Help": "Open the control panel in Saved Messages when inline mode is unavailable in the current chat.", "Help_fa": "باز کردن پنل در پیام‌های ذخیره‌شده؛ برای گفتگوهایی که اینلاین در آن‌ها در دسترس نیست."},
    },
}
client.HELP.update({__NAME__: __INFO__})

PAGES_COUNT = 10

TEXT = {
    "home_title": ("TNT SELF · CONTROL CENTER", "مرکز کنترل TNT SELF"),
    "account": ("Account", "حساب"),
    "settings": ("Settings", "تنظیمات"),
    "enabled": ("Enabled", "فعال"),
    "disabled": ("Disabled", "غیرفعال"),
    "wait": ("⏳ Please wait...", "⏳ لطفاً صبر کن..."),
    "open_failed": ("Could not open the panel. Try PanelPv in Saved Messages.", "باز کردن پنل ناموفق بود؛ دستور PanelPv را در پیام‌های ذخیره‌شده اجرا کن."),
    "saved_failed": ("Could not open the panel in Saved Messages.", "باز کردن پنل در پیام‌های ذخیره‌شده ناموفق بود."),
    "on": ("ON", "روشن"),
    "off": ("OFF", "خاموش"),
    "intro": ("Choose a category to manage your account. Changes are saved instantly.", "برای مدیریت حساب یک بخش را انتخاب کن. تغییرات بلافاصله ذخیره می‌شوند."),
    "personal": ("Your personal Telegram control center", "مرکز مدیریت شخصی تلگرام"),
    "tap": ("Tap a setting to change it. Use the arrows to browse sections.", "برای تغییر تنظیمات روی آن بزن. برای جابه‌جایی بین بخش‌ها از فلش‌ها استفاده کن."),
    "previous": ("‹ Previous", "‹ قبلی"),
    "next": ("Next ›", "بعدی ›"),
    "home": ("⌂ Main menu", "⌂ منوی اصلی"),
    "close": ("✕ Close", "✕ بستن"),
    "self": ("━━ 🔐 Self ━━", "━━ 🔐 سلف ━━"),
    "profile": ("━━ 👤 Profile ━━", "━━ 👤 پروفایل ━━"),
    "activity": ("━━ ⚡ Activity ━━", "━━ ⚡ فعالیت ━━"),
    "security": ("━━ 🛡 Security ━━", "━━ 🛡 امنیت ━━"),
    "automation": ("━━ 🔁 Repeat & Reaction ━━", "━━ 🔁 تکرار و واکنش ━━"),
    "message_handling": ("━━ 🧹 Message Handling ━━", "━━ 🧹 مدیریت پیام ━━"),
    "extra": ("━━ ✨ Extra Modules ━━", "━━ ✨ امکانات بیشتر ━━"),
    "antispam_type": ("━━ 🛡 AntiSpam Type ━━", "━━ 🛡 نوع ضداسپم ━━"),
    "time_font": ("━━ 🕒 Time Font ━━", "━━ 🕒 فونت ساعت ━━"),
    "edit_style": ("━━ 📝 Edit Style ━━", "━━ 📝 سبک ویرایش ━━"),
    "action_targets": ("━━ 🎭 Action Targets ━━", "━━ 🎭 مقصد اکشن ━━"),
    "action_type": ("━━ 🎙 Action Type ━━", "━━ 🎙 نوع اکشن ━━"),
    "filters": ("━━ 📥 Private Filters ━━", "━━ 📥 فیلترهای خصوصی ━━"),
    "theme": ("━━ 🎨 Theme ━━", "━━ 🎨 پوسته ━━"),
    "icon_pack": ("━━ 😀 Icon Pack ━━", "━━ 😀 مجموعه آیکون ━━"),
    "button_style": ("━━ 🔲 Button Style ━━", "━━ 🔲 سبک دکمه ━━"),
    "compact": ("━━ 📐 Compact Mode ━━", "━━ 📐 حالت فشرده ━━"),
    "dashboard": ("━━ 📊 Category Dashboard ━━", "━━ 📊 داشبورد دسته‌ها ━━"),
    "backup": ("━━ 💾 Backup & Reset ━━", "━━ 💾 پشتیبان و بازنشانی ━━"),
    "view_config": ("📤 View Current Config", "📤 مشاهده تنظیمات فعلی"),
    "reset_all": ("♻️ Reset All To Default", "♻️ بازنشانی همه تنظیمات"),
    "reset_warn": ("⚠️ Reset ALL settings to their defaults? This cannot be undone.", "⚠️ همه تنظیمات به حالت پیش‌فرض برگردند؟ این کار قابل بازگشت نیست."),
    "yes_reset": ("✅ Yes, reset", "✅ بله، بازنشانی کن"),
    "cancel": ("❌ Cancel", "❌ انصراف"),
    "reset_done": ("✅ All settings were reset to their defaults.", "✅ همه تنظیمات به حالت پیش‌فرض برگشتند."),
    "config_title": ("📤 Current configuration", "📤 تنظیمات فعلی"),
    "back": ("↩️ Back", "↩️ بازگشت"),
    "closed": ("✦ The control panel was closed.", "✦ پنل مدیریت بسته شد."),
    "same_page": ("You are already on this page.", "هم‌اکنون در همین صفحه هستی."),
    "enabled_all": ("Enabled all settings in", "همه تنظیمات این دسته فعال شد:"),
    "disabled_all": ("Disabled all settings in", "همه تنظیمات این دسته غیرفعال شد:"),
    "self_allowed": ("Self is enabled in this chat", "سلف‌بات در این گفتگو فعال شد"),
    "self_blocked": ("Self is disabled in this chat", "سلف‌بات در این گفتگو غیرفعال شد"),
    "for_chat_on": ("Enabled for this chat", "برای این گفتگو فعال شد"),
    "for_chat_off": ("Disabled for this chat", "برای این گفتگو غیرفعال شد"),
    "changed": ("Updated", "به‌روزرسانی شد"),
    "not_found": ("This setting is no longer available.", "این تنظیم دیگر در دسترس نیست."),
    "invalid": ("Invalid panel action.", "درخواست پنل معتبر نیست."),
}

PAGE_META = {
    1: ("⚙️", "General", "تنظیمات پایه سلف، پروفایل و فعالیت"),
    2: ("🔁", "Automation", "تکرار، واکنش، مدیریت پیام و خواندن پیام‌ها"),
    3: ("✨", "Extra", "امکانات تکمیلی و تنظیمات ضداسپم"),
    4: ("🕒", "Time & Fonts", "انتخاب فونت و پیش‌نمایش ساعت"),
    5: ("📝", "Edit Style", "انتخاب سبک قالب‌بندی پیام‌های ویرایش‌شده"),
    6: ("🎭", "Actions", "مدیریت اکشن‌ها و مقصد اجرای آن‌ها"),
    7: ("📥", "Filters", "مدیریت فیلتر رسانه و پیام خصوصی"),
    8: ("🎨", "Appearance", "شخصی‌سازی پوسته، آیکون و دکمه‌ها"),
    9: ("📊", "Dashboard", "نمای کلی و فعال‌سازی گروهی تنظیمات"),
    10: ("💾", "Backup", "مشاهده پیکربندی و بازنشانی تنظیمات"),
}
PAGE_META_FA = {
    1: "تنظیمات پایه سلف، پروفایل و فعالیت",
    2: "تکرار، واکنش، مدیریت پیام و خواندن پیام‌ها",
    3: "امکانات تکمیلی و تنظیمات ضداسپم",
    4: "انتخاب فونت و پیش‌نمایش ساعت",
    5: "انتخاب سبک قالب‌بندی پیام‌های ویرایش‌شده",
    6: "مدیریت اکشن‌ها و مقصد اجرای آن‌ها",
    7: "مدیریت فیلتر رسانه و پیام خصوصی",
    8: "شخصی‌سازی پوسته، آیکون و دکمه‌ها",
    9: "نمای کلی و فعال‌سازی گروهی تنظیمات",
    10: "مشاهده پیکربندی و بازنشانی تنظیمات",
}

BASE_BOOL_DEFAULTS = {
    "SELFALL": "ON", "ONLINE_MODE": "OFF", "QUICK_MODE": "ON", "NAME_MODE": "OFF", "BIO_MODE": "OFF",
    "SIMILAR_MODE": "OFF", "AUTO_MODE": "OFF", "SIGN_MODE": "OFF", "EMOJI_MODE": "OFF", "MEDIAPV_MODE": "OFF",
    "TIMER_MODE": "OFF", "MUTEPV_MODE": "OFF", "LOVKPV_MODE": "OFF", "ANTI_SPAM": "ON",
    "REPEAT_ALL": "OFF", "REACTION_ALL": "OFF", "POKER_ALL": "OFF",
    "ANTIFORWARD_MODE": "OFF", "ANTIEDIT_MODE": "OFF", "AUTODELETE_MODE": "OFF", "AUTOEDIT_MODE": "OFF",
    "SMEDIT_MODE": "OFF", "DELENEMY_MSGS": "OFF", "READALL_MODE": "OFF", "READMENTION_MODE": "OFF",
    "READPV_MODE": "OFF", "READGP_MODE": "OFF", "READCH_MODE": "OFF",
    "RMUSIC_MODE": "OFF", "AUTOTR_MODE": "OFF", "COMMENT_MODE": "OFF", "LOVE_MODE": "OFF", "ALARM_MODE": "OFF",
    "WELCOME_MODE": "OFF", "GOODBY_MODE": "OFF", "AUTOJOIN_MODE": "OFF", "AUTOLEAVE_MODE": "OFF",
    "CHSIGN_MODE": "OFF", "ANTISPAMPV_MODE": "OFF", "ANTISPAMPVWARN_MODE": "OFF",
    "COPYACTION_MODE": "OFF", "ACTION_MODE": "OFF", "COMPACT_MODE": "OFF",
}
EXTRA_DEFAULTS = {"PANEL_THEME": "classic", "PANEL_ICON": "default", "BUTTON_STYLE": "classic"}
LIST_DEFAULTS = {
    "SELFCHATS": [], "REPEAT_CHATS": [], "REACTION_CHATS": [], "POKER_CHATS": [],
    "READ_CHATS": [], "COPYACTION_CHATS": [], "ACTION_CHATS": [],
}
CATEGORY_KEYS = {
    "profile": ("👤 Profile", ["NAME_MODE", "BIO_MODE", "SIMILAR_MODE", "SIGN_MODE", "EMOJI_MODE"]),
    "activity": ("⚡ Activity", ["ONLINE_MODE", "QUICK_MODE", "AUTO_MODE", "TIMER_MODE", "MEDIAPV_MODE", "MUTEPV_MODE", "LOVKPV_MODE"]),
    "security": ("🛡 Security", ["ANTI_SPAM", "ANTIFORWARD_MODE", "ANTIEDIT_MODE", "DELENEMY_MSGS", "ANTISPAMPV_MODE", "ANTISPAMPVWARN_MODE"]),
    "automation": ("🔁 Automation", ["REPEAT_ALL", "REACTION_ALL", "POKER_ALL", "AUTODELETE_MODE", "AUTOEDIT_MODE", "SMEDIT_MODE", "READALL_MODE", "READMENTION_MODE", "READPV_MODE", "READGP_MODE", "READCH_MODE"]),
    "extra": ("✨ Extra", ["RMUSIC_MODE", "AUTOTR_MODE", "COMMENT_MODE", "LOVE_MODE", "ALARM_MODE", "WELCOME_MODE", "GOODBY_MODE", "AUTOJOIN_MODE", "AUTOLEAVE_MODE", "CHSIGN_MODE"]),
}
CATEGORY_FA = {
    "profile": "👤 پروفایل", "activity": "⚡ فعالیت", "security": "🛡 امنیت",
    "automation": "🔁 خودکارسازی", "extra": "✨ امکانات بیشتر",
}
THEMES = {
    "classic": ("ᯓ", "▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭▭"),
    "elegant": ("✧", "•───────────────────•"),
    "modern": ("▸", "▰▰▰▰▰▰▰▰▰▰▰▰"),
    "minimal": ("·", "─────────────────────"),
    "neon": ("⚡", "╍╍╍╍╍╍╍╍╍╍╍╍╍╍"),
    "nature": ("🌿", "∼∼∼∼∼∼∼∼∼∼∼∼∼∼"),
}
ICON_PACKS = {
    "default": ("🟢", "⚪️", "Default", "پیش‌فرض"),
    "apple": ("✅", "⭕️", "Apple", "اپل"),
    "simple": ("✓", "✗", "Simple", "ساده"),
    "round": ("🔘", "⚫️", "Round", "گرد"),
    "mono": ("●", "○", "Mono", "تک‌رنگ"),
}
BUTTON_WRAPS = {
    "classic": ("« ", " »"), "circle": ("( ", " )"), "square": ("[ ", " ]"),
    "minimal": ("", ""), "arrow": ("➜ ", ""),
}
MODE_NAMES = {
    "SELFCHATS": ("Self in this chat", "سلف در این گفتگو"),
    "SELFALL": ("Self in all chats", "سلف در همه گفتگوها"),
    "NAME_MODE": ("Name", "نام"), "BIO_MODE": ("Bio", "بیو"),
    "SIMILAR_MODE": ("Similar", "مشابه‌سازی"), "SIGN_MODE": ("Sign", "امضا"),
    "EMOJI_MODE": ("Emoji", "ایموجی"), "ONLINE_MODE": ("Online", "آنلاین"),
    "QUICK_MODE": ("Quick replies", "پاسخ سریع"), "AUTO_MODE": ("Auto", "خودکار"),
    "TIMER_MODE": ("Timer save", "ذخیره زمان‌دار"), "MEDIAPV_MODE": ("Media save", "ذخیره رسانه"),
    "MUTEPV_MODE": ("Mute private", "بی‌صداکردن خصوصی"), "LOVKPV_MODE": ("Lock private", "قفل خصوصی"),
    "ANTI_SPAM": ("Anti spam", "ضداسپم"), "REPEAT_ALL": ("Repeat", "تکرار"),
    "REACTION_ALL": ("Reaction", "واکنش"), "POKER_ALL": ("Poker", "پوکر"),
    "ANTIFORWARD_MODE": ("Anti forward", "ضد فوروارد"), "ANTIEDIT_MODE": ("Anti edit", "ضد ویرایش"),
    "AUTODELETE_MODE": ("Auto delete", "حذف خودکار"), "AUTOEDIT_MODE": ("Auto edit", "ویرایش خودکار"),
    "SMEDIT_MODE": ("Smart edit", "ویرایش هوشمند"), "DELENEMY_MSGS": ("Delete enemy messages", "حذف پیام دشمن"),
    "READALL_MODE": ("Mark all read", "خواندن همه"), "READMENTION_MODE": ("Mark mentions read", "خواندن منشن‌ها"),
    "READPV_MODE": ("Mark private read", "خواندن خصوصی"), "READGP_MODE": ("Mark groups read", "خواندن گروه‌ها"),
    "READCH_MODE": ("Mark channels read", "خواندن کانال‌ها"), "RMUSIC_MODE": ("Random music", "موسیقی تصادفی"),
    "AUTOTR_MODE": ("Auto translate", "ترجمه خودکار"), "COMMENT_MODE": ("Comment", "نظر"),
    "LOVE_MODE": ("Love", "علاقه"), "ALARM_MODE": ("Alarm", "هشدار"),
    "WELCOME_MODE": ("Welcome", "خوشامدگویی"), "GOODBY_MODE": ("Goodbye", "خداحافظی"),
    "AUTOJOIN_MODE": ("Auto join", "عضویت خودکار"), "AUTOLEAVE_MODE": ("Auto leave", "خروج خودکار"),
    "CHSIGN_MODE": ("Channel sign", "امضای کانال"), "ANTISPAMPV_MODE": ("Anti-spam private", "ضداسپم خصوصی"),
    "ANTISPAMPVWARN_MODE": ("Anti-spam warning", "هشدار ضداسپم"), "COPYACTION_MODE": ("Copy action all", "کپی اکشن همه"),
    "ACTION_MODE": ("Send action all", "ارسال اکشن همه"), "COMPACT_MODE": ("Compact labels", "عنوان فشرده"),
    "READ_CHATS": ("Read in this chat", "خواندن در این گفتگو"),
    "COPYACTION_CHATS": ("Copy action in this chat", "کپی اکشن در این گفتگو"),
    "ACTION_CHATS": ("Send action in this chat", "ارسال اکشن در این گفتگو"),
    "TIME_FONT": ("Time font", "فونت ساعت"), "EDIT_MODE": ("Edit style", "سبک ویرایش"),
    "ANTISPAMPV_TYPE": ("Anti-spam type", "نوع ضداسپم"),
    "PANEL_THEME": ("Panel theme", "پوسته پنل"), "PANEL_ICON": ("Icon pack", "مجموعه آیکون"),
    "BUTTON_STYLE": ("Button style", "سبک دکمه"),
}
MODE_ICONS = {
    "ANTI": "🛡", "MUTE": "🔇", "LOCK": "🔒", "READ": "📖", "AUTO": "🤖",
    "QUICK": "⚡", "TIME": "🕒", "TIMER": "🕒", "LOVE": "❤️", "REACTION": "❤️",
    "EDIT": "✏️", "REPEAT": "🔁", "POKER": "🎮", "FILTER": "🚫", "WELCOME": "👋",
    "GOODBY": "👋", "ACTION": "🎭", "SIGN": "✍️", "BIO": "👤", "NAME": "👤",
}

def _account(event):
    return getattr(event.client, "user", None) or event.client

def _db(event):
    account = _account(event)
    return getattr(account, "DB", None) or getattr(event.client, "DB", None)

def _language(event):
    return get_language("self", account_db=_db(event), global_db=client.DB)

def _tx(event, key):
    en, fa = TEXT[key]
    return fa if _language(event) == "fa" else en

def _name(event, key):
    en, fa = MODE_NAMES.get(key, (key.replace("_", " ").title(), key.replace("_", " ")))
    db = _db(event)
    if db and db.get_key("COMPACT_MODE") == "ON":
        en = en.split()[-1]
        fa = fa.split()[-1]
    return fa if _language(event) == "fa" else en

def _icon(key):
    for token, icon in MODE_ICONS.items():
        if token in key:
            return icon
    return "▹"

def _mention(event):
    account = _account(event)
    me = getattr(account, "me", None)
    return client.functions.mention(me) if me else "—"

def _onoff(event, enabled):
    db = _db(event)
    pack = (db.get_key("PANEL_ICON") if db else None) or "default"
    on, off, _, _ = ICON_PACKS.get(pack, ICON_PACKS["default"])
    return on if enabled else off

def _wrap(event):
    db = _db(event)
    style = (db.get_key("BUTTON_STYLE") if db else None) or "classic"
    return BUTTON_WRAPS.get(style, BUTTON_WRAPS["classic"])

def _progress(enabled, total, length=10):
    if total <= 0:
        return "▱" * length
    filled = max(0, min(length, round(enabled / total * length)))
    return "▰" * filled + "▱" * (length - filled)

def _defaults(event):
    keys = dict(BASE_BOOL_DEFAULTS)
    for key in getattr(client.functions, "PVFILTERS", []):
        keys[key] = "OFF"
    return keys

def _counts(event):
    db = _db(event)
    enabled = disabled = 0
    for key, default in _defaults(event).items():
        value = (db.get_key(key) if db else None) or default
        if value == "ON":
            enabled += 1
        else:
            disabled += 1
    return enabled, disabled

def _category_stats(event):
    db = _db(event)
    return [(key, sum(1 for item in keys if ((db.get_key(item) if db else None) or BASE_BOOL_DEFAULTS.get(item, "OFF")) == "ON"), len(keys))
            for key, (_, keys) in CATEGORY_KEYS.items()]

def _header(event, page):
    enabled, disabled = _counts(event)
    total = enabled + disabled
    percent = round(enabled / total * 100) if total else 0
    db = _db(event)
    theme = (db.get_key("PANEL_THEME") if db else None) or "classic"
    deco, line = THEMES.get(theme, THEMES["classic"])
    lang = _language(event)
    if page == 0:
        title = _tx(event, "home_title")
        intro = _tx(event, "intro")
        personal = _tx(event, "personal")
        return (f"╭{line}╮\n      {deco} **{title}** {deco}\n╰{line}╯\n\n"
                f"👤 **{_tx(event, 'account')}:** {_mention(event)}\n"
                f"⚙️ **{_tx(event, 'settings')}:** {enabled} {_tx(event, 'enabled')} · {disabled} {_tx(event, 'disabled')}\n"
                f"{_progress(enabled, total)}  **{percent}%**\n\n{intro}\n\n{line}\n**{personal}**")
    icon, name, desc = PAGE_META.get(page, ("❈", "Panel", ""))
    title = _tx(event, "home_title")
    description = PAGE_META_FA.get(page, desc) if lang == "fa" else desc
    return (f"╭{line}╮\n      {deco} **{title}** {deco}\n╰{line}╯\n\n"
            f"👤 **{_tx(event, 'account')}:** {_mention(event)}\n"
            f"🧭 **{icon} {name if lang == 'en' else {1:'عمومی',2:'خودکارسازی',3:'امکانات بیشتر',4:'زمان و فونت',5:'سبک ویرایش',6:'اکشن‌ها',7:'فیلترها',8:'ظاهر',9:'داشبورد',10:'پشتیبان'}[page]}**\n"
            f"✅ {_tx(event, 'enabled')}: **{enabled}**   ⚪ {_tx(event, 'disabled')}: **{disabled}**\n"
            f"{_progress(enabled, total)}  **{percent}%**\n\n{line}\n{description}\n\n{line}\n"
            f"**{_tx(event, 'tap')}**")

def _button(event, label, data):
    return Button.inline(label, data=data)

def _section(event, key):
    return [_button(event, _tx(event, key), "Empty")]

def _mode_button(event, key, value_type="Turn", value=None, default="OFF", show=None):
    db = _db(event)
    current = db.get_key(key) if db else None
    current = default if current is None else current
    label = show or f"{_icon(key)} {_name(event, key)}"
    left, right = _wrap(event)
    if value_type == "Turn":
        target = "OFF" if current == "ON" else "ON"
        active = current == "ON"
        action = "Turn"
    elif value_type == "Mode":
        active = str(current) == str(value)
        target = value
        action = "Mode"
    elif value_type == "ModeDel":
        active = str(current) == str(value)
        target = value
        action = "ModeDel"
    else:
        raise ValueError("Unsupported panel button type")
    chatid = getattr(event, "_panel_chatid", getattr(event, "chat_id", 0))
    page = getattr(event, "_panel_page", 1)
    return _button(event, f"{left}{_onoff(event, active)} {label}{right}", f"Set:{key}:{target}:{action}:{chatid}:{page}")

def _chat_button(event, key, chatid, default=None, show=None):
    db = _db(event)
    chats = (db.get_key(key) if db else None) or default or []
    try:
        contains = int(chatid) in [int(x) for x in chats]
    except (TypeError, ValueError):
        contains = False
    adding = not contains
    active = adding if key == "SELFCHATS" else contains
    left, right = _wrap(event)
    label = show or f"{_icon(key)} {_name(event, key)}"
    target = "add" if adding else "del"
    panel_chatid = getattr(event, "_panel_chatid", getattr(event, "chat_id", 0))
    panel_page = getattr(event, "_panel_page", 1)
    return _button(event, f"{left}{_onoff(event, active)} {label}{right}", f"Set:{key}:{target}:Chat:{panel_chatid}:{panel_page}")

def _chatmode_button(event, key, chatid, value, default=None, show=None):
    db = _db(event)
    chats = (db.get_key(key) if db else None) or default or {}
    active = str(chats.get(int(chatid), "")) == str(value) if isinstance(chats, dict) else False
    left, right = _wrap(event)
    label = show or f"{_icon(key)} {_name(event, key)} · {value}"
    panel_chatid = getattr(event, "_panel_chatid", getattr(event, "chat_id", 0))
    panel_page = getattr(event, "_panel_page", 1)
    return _button(event, f"{left}{_onoff(event, active)} {label}{right}", f"Set:{key}:{value}:ChatMode:{panel_chatid}:{panel_page}")

def _chunks(items, size=2):
    return [items[i:i + size] for i in range(0, len(items), size)]

def _build_page(event, chatid, page):
    event._panel_chatid = int(chatid)
    event._panel_page = int(page)
    rows = []
    if page == 1:
        rows += _section(event, "self")
        rows.append([_chat_button(event, "SELFCHATS", chatid, []), _mode_button(event, "SELFALL", default="ON")])
        rows += _section(event, "profile")
        rows += _chunks([_mode_button(event, key) for key in ("NAME_MODE", "BIO_MODE", "SIMILAR_MODE", "SIGN_MODE", "EMOJI_MODE")])
        rows += _section(event, "activity")
        rows += _chunks([_mode_button(event, key, default="ON" if key == "QUICK_MODE" else "OFF") for key in ("ONLINE_MODE", "QUICK_MODE", "AUTO_MODE", "TIMER_MODE", "MEDIAPV_MODE", "MUTEPV_MODE", "LOVKPV_MODE")])
        rows += _section(event, "security")
        rows.append([_mode_button(event, "ANTI_SPAM", default="ON")])
    elif page == 2:
        rows += _section(event, "automation")
        for key in ("REPEAT", "REACTION", "POKER"):
            rows.append([_chat_button(event, key + "_CHATS", chatid, []), _mode_button(event, key + "_ALL")])
        rows += _section(event, "message_handling")
        keys = ["ANTIFORWARD_MODE", "ANTIEDIT_MODE", "AUTODELETE_MODE", "AUTOEDIT_MODE", "SMEDIT_MODE", "DELENEMY_MSGS", "READALL_MODE", "READMENTION_MODE", "READPV_MODE", "READGP_MODE", "READCH_MODE"]
        controls = [_mode_button(event, key) for key in keys]
        controls.insert(5, _chat_button(event, "READ_CHATS", chatid, []))
        rows += _chunks(controls, 2)
    elif page == 3:
        rows += _section(event, "extra")
        keys = ["RMUSIC_MODE", "AUTOTR_MODE", "COMMENT_MODE", "LOVE_MODE", "ALARM_MODE", "WELCOME_MODE", "GOODBY_MODE", "AUTOJOIN_MODE", "AUTOLEAVE_MODE", "CHSIGN_MODE", "ANTISPAMPV_MODE", "ANTISPAMPVWARN_MODE"]
        rows += _chunks([_mode_button(event, key) for key in keys], 2)
        rows += _section(event, "antispam_type")
        rows.append([_mode_button(event, "ANTISPAMPV_TYPE", "Mode", "Mute", "Mute", "🔇 Mute" if _language(event) == "en" else "🔇 بی‌صدا"),
                     _mode_button(event, "ANTISPAMPV_TYPE", "Mode", "Block", "Mute", "⛔ Block" if _language(event) == "en" else "⛔ مسدود")])
    elif page == 4:
        rows += _section(event, "time_font")
        now = datetime.now().strftime("%H:%M")
        options = [("random", "🎲 Random"), ("random2", "🎲 Random 2")]
        for key, font in enumerate(getattr(client.functions, "FONTS", [])):
            options.append((font, client.functions.create_font(now, font)))
        rows += _chunks([_mode_button(event, "TIME_FONT", "Mode", value, 1, label) for value, label in options], 2)
    elif page == 5:
        rows += _section(event, "edit_style")
        rows += _chunks([_mode_button(event, "EDIT_MODE", "ModeDel", value, "", value.title()) for value in getattr(client.functions, "EDITS", {})], 2)
    elif page == 6:
        rows += _section(event, "action_targets")
        rows.append([_chat_button(event, "COPYACTION_CHATS", chatid, [], "📋 Copy Action"),
                     _mode_button(event, "COPYACTION_MODE", default="OFF", show="📋 Copy Action All")])
        rows.append([_chat_button(event, "ACTION_CHATS", chatid, [], "🎭 Action"),
                     _mode_button(event, "ACTION_MODE", default="OFF", show="🎭 Action All")])
        rows += _section(event, "action_type")
        actions = getattr(client.functions, "ACTIONS", [])
        rows += _chunks([_mode_button(event, "ACTION_TYPE", "Mode", action, "random", action.replace("record-", "Rec ").title()) for action in actions], 3)
    elif page == 7:
        rows += _section(event, "filters")
        filters = getattr(client.functions, "PVFILTERS", [])
        rows += _chunks([_mode_button(event, key, default="OFF", show=key.split("_")[-1].title()) for key in filters], 2)
    elif page == 8:
        rows += _section(event, "theme")
        rows += _chunks([_mode_button(event, "PANEL_THEME", "Mode", key, "classic", f"{deco} {key.title()}") for key, (deco, _) in THEMES.items()], 2)
        rows += _section(event, "icon_pack")
        rows += _chunks([_mode_button(event, "PANEL_ICON", "Mode", key, "default", f"{on}{off} {name_fa if _language(event) == 'fa' else name}") for key, (on, off, name, name_fa) in ICON_PACKS.items()], 2)
        rows += _section(event, "button_style")
        rows += _chunks([_mode_button(event, "BUTTON_STYLE", "Mode", key, "classic", f"{left}{key.title()}{right}" if left or right else key.title()) for key, (left, right) in BUTTON_WRAPS.items()], 2)
        rows += _section(event, "compact")
        rows.append([_mode_button(event, "COMPACT_MODE")])
    elif page == 9:
        rows += _section(event, "dashboard")
        for key, (label, _) in CATEGORY_KEYS.items():
            title = CATEGORY_FA[key] if _language(event) == "fa" else label
            on = "فعال‌سازی همه" if _language(event) == "fa" else "Enable all"
            off = "غیرفعال‌سازی همه" if _language(event) == "fa" else "Disable all"
            rows.append([_button(event, f"✅ {on} {title}", f"Bulk:{key}:ON:{chatid}:9"),
                         _button(event, f"❌ {off} {title}", f"Bulk:{key}:OFF:{chatid}:9")])
    elif page == 10:
        rows += _section(event, "backup")
        rows.append([_button(event, _tx(event, "view_config"), f"ViewConfig:{chatid}:10")])
        rows.append([_button(event, _tx(event, "reset_all"), f"ResetAsk:{chatid}:10")])
    return rows

def _home_buttons(event, chatid):
    sections = [
        ("🔐 Account & Profile", "🔐 حساب و پروفایل", 1),
        ("🔁 Automation", "🔁 خودکارسازی", 2),
        ("✨ Extra Modules", "✨ امکانات بیشتر", 3),
        ("🕒 Time & Fonts", "🕒 زمان و فونت", 4),
        ("📝 Edit Style", "📝 سبک ویرایش", 5),
        ("🎭 Actions", "🎭 اکشن‌ها", 6),
        ("🛡 Filters & Security", "🛡 فیلتر و امنیت", 7),
        ("🎨 Appearance", "🎨 ظاهر پنل", 8),
        ("📊 Dashboard", "📊 داشبورد", 9),
        ("💾 Backup & Reset", "💾 پشتیبان و بازنشانی", 10),
    ]
    fa = _language(event) == "fa"
    buttons = [Button.inline(fa_label if fa else en_label, data=f"Page:{chatid}:{page}") for en_label, fa_label, page in sections]
    return _chunks(buttons, 2)

def _nav(event, chatid, page):
    prev_page = page - 1 if page > 1 else PAGES_COUNT
    next_page = page + 1 if page < PAGES_COUNT else 1
    return [[_button(event, _tx(event, "previous"), f"Page:{chatid}:{prev_page}"),
             _button(event, _tx(event, "next"), f"Page:{chatid}:{next_page}")],
            [_button(event, _tx(event, "home"), f"Page:{chatid}:0")]]

def _inline_only(rows):
    """Rebuild every keyboard item as an inline button to prevent mixed markup."""
    normalized = []
    for row in rows or []:
        if not isinstance(row, (list, tuple)):
            row = [row]
        clean_row = []
        for item in row:
            raw = item[0] if isinstance(item, tuple) and item else item
            label = getattr(raw, "text", None)
            data = getattr(raw, "data", None)
            if label is None:
                continue
            if data is None:
                data = b"Empty"
            clean_row.append(Button.inline(str(label), data=data))
        if clean_row:
            normalized.append(clean_row)
    return normalized


def _buttons(event, chatid, page):
    rows = _home_buttons(event, chatid) if page == 0 else _build_page(event, chatid, page) + _nav(event, chatid, page)
    rows.append([_button(event, _tx(event, "close"), "ClosePanel")])
    return _inline_only(rows)

def _render(event, page):
    text = _header(event, page)
    if page == 9:
        lines = []
        for key, enabled, total in _category_stats(event):
            label = CATEGORY_FA[key] if _language(event) == "fa" else CATEGORY_KEYS[key][0]
            lines.append(f"{label}  {_progress(enabled, total, 8)}  {enabled}/{total}")
        if lines:
            text += "\n\n" + "\n".join(lines)
    return text

@client.Command(command="Panel")
async def panel(event):
    await event.edit(_tx(event, "wait"))
    try:
        result = await event.client.inline_query(client.bot.me.username, f"Panel:{event.chat_id}:0")
        if not result:
            return await event.edit("پنل اینلاین در دسترس نیست؛ دستور PanelPv را در پیام‌های ذخیره‌شده اجرا کن." if _language(event) == "fa" else "Inline panel is unavailable. Try PanelPv in Saved Messages.")
        await result[0].click(event.chat_id)
        await event.delete()
    except Exception as exc:
        await event.edit(_tx(event, "open_failed") + "\n" + str(exc)[:180])

@client.Command(command="PanelPv")
async def panelpv(event):
    await event.edit(_tx(event, "wait"))
    try:
        result = await event.client.inline_query(client.bot.me.username, f"Panel:{event.chat_id}:0")
        if not result:
            return await event.edit("پنل اینلاین در دسترس نیست." if _language(event) == "fa" else "Inline panel is unavailable.")
        await result[0].click(event.client.me.id)
        await event.delete()
    except Exception as exc:
        await event.edit(_tx(event, "saved_failed") + "\n" + str(exc)[:180])

@client.Inline(pattern=r"Panel:(-?\d+):(\d+)")
async def inlinepanel(event):
    page = max(0, min(PAGES_COUNT, int(event.pattern_match.group(2))))
    chatid = int(event.pattern_match.group(1))
    await event.answer([event.builder.article("TNT SELF · Control Center", text=_render(event, page), buttons=_buttons(event, chatid, page))])

@client.Callback(data=r"^Page:(-?\d+):(\d+)$")
async def panelpages(event):
    chatid, page = int(event.data_match.group(1)), int(event.data_match.group(2))
    page = max(0, min(PAGES_COUNT, page))
    await event.edit(text=_render(event, page), buttons=_buttons(event, chatid, page))

@client.Callback(data=r"^Empty$")
async def panel_empty(event):
    await event.answer()

@client.Callback(data=r"^Set:([^:]+):([^:]*):([^:]+):(-?\d+):(\d+)$")
async def setpanel(event):
    key, value, action, panel_chatid, panel_page = [event.data_match.group(i).decode("utf-8") for i in (1, 2, 3, 4, 5)]
    panel_chatid, panel_page = int(panel_chatid), max(0, min(PAGES_COUNT, int(panel_page)))
    allowed = set(_defaults(event)) | set(EXTRA_DEFAULTS) | {
        "SELFCHATS", "REPEAT_CHATS", "REACTION_CHATS", "POKER_CHATS", "READ_CHATS",
        "COPYACTION_CHATS", "ACTION_CHATS", "TIME_FONT", "EDIT_MODE", "ACTION_TYPE", "ANTISPAMPV_TYPE",
    }
    if key not in allowed:
        return await event.answer(_tx(event, "not_found"), alert=True)
    db = _db(event)
    if action == "Turn":
        if value not in ("ON", "OFF"):
            return await event.answer(_tx(event, "invalid"), alert=True)
        db.set_key(key, value)
        notice = f"{_name(event, key)} · {_tx(event, 'on' if value == 'ON' else 'off')}"
    elif action in ("Mode", "ModeDel"):
        current = db.get_key(key)
        new_value = None if action == "ModeDel" and str(current) == value else value
        db.set_key(key, new_value)
        notice = f"{_name(event, key)} · {new_value or 'OFF'}"
    elif action == "Chat":
        chats = db.get_key(key) or []
        if not isinstance(chats, list):
            chats = list(chats) if isinstance(chats, (tuple, set)) else []
        chatid = panel_chatid
        if value == "add" and chatid not in chats:
            chats.append(chatid)
        elif value == "del":
            chats = [item for item in chats if int(item) != chatid]
        else:
            return await event.answer(_tx(event, "invalid"), alert=True)
        db.set_key(key, chats)
        if key == "SELFCHATS":
            notice = _tx(event, "self_blocked" if value == "add" else "self_allowed")
        else:
            notice = _tx(event, "for_chat_on" if value == "add" else "for_chat_off")
    elif action == "ChatMode":
        chats = db.get_key(key) or {}
        if not isinstance(chats, dict):
            chats = {}
        chats[panel_chatid] = value
        db.set_key(key, chats)
        notice = f"{_name(event, key)} · {value}"
    else:
        return await event.answer(_tx(event, "invalid"), alert=True)
    page = panel_page
    await event.edit(text=notice + "\n\n" + _render(event, page), buttons=_buttons(event, panel_chatid, page))

@client.Callback(data=r"^Bulk:([a-z]+):(ON|OFF):(-?\d+):(\d+)$")
async def bulkaction(event):
    category, state = event.data_match.group(1).decode("utf-8"), event.data_match.group(2).decode("utf-8")
    panel_chatid, panel_page = int(event.data_match.group(3)), int(event.data_match.group(4))
    if category not in CATEGORY_KEYS:
        return await event.answer(_tx(event, "invalid"), alert=True)
    db = _db(event)
    for key in CATEGORY_KEYS[category][1]:
        db.set_key(key, state)
    label = CATEGORY_FA[category] if _language(event) == "fa" else CATEGORY_KEYS[category][0]
    notice = f"{_tx(event, 'enabled_all' if state == 'ON' else 'disabled_all')} {label}"
    await event.edit(text=notice + "\n\n" + _render(event, panel_page), buttons=_buttons(event, panel_chatid, panel_page))

@client.Callback(data=r"^ViewConfig:(-?\d+):(\d+)$")
async def viewconfig(event):
    chatid, page = int(event.data_match.group(1)), int(event.data_match.group(2))
    db = _db(event)
    lines = [_tx(event, "config_title"), ""]
    for key, default in _defaults(event).items():
        value = db.get_key(key)
        lines.append(f"• {key}: {value if value is not None else default}")
    for key, default in EXTRA_DEFAULTS.items():
        value = db.get_key(key)
        lines.append(f"• {key}: {value if value is not None else default}")
    for key in ("TIME_FONT", "EDIT_MODE", "ACTION_TYPE", "ANTISPAMPV_TYPE"):
        value = db.get_key(key)
        if value is not None:
            lines.append(f"• {key}: {value}")
    buttons = [[_button(event, _tx(event, "back"), f"Page:{chatid}:{page}")]]
    await event.edit(text="\n".join(lines)[:3900], buttons=buttons)

@client.Callback(data=r"^ResetAsk:(-?\d+):(\d+)$")
async def resetask(event):
    chatid, page = int(event.data_match.group(1)), int(event.data_match.group(2))
    buttons = [[_button(event, _tx(event, "yes_reset"), f"ResetConfirm:{chatid}:{page}"),
                _button(event, _tx(event, "cancel"), f"Page:{chatid}:{page}")]]
    await event.edit(text=_tx(event, "reset_warn"), buttons=buttons)

@client.Callback(data=r"^ResetConfirm:(-?\d+):(\d+)$")
async def resetconfirm(event):
    chatid, page = int(event.data_match.group(1)), int(event.data_match.group(2))
    db = _db(event)
    for key, default in _defaults(event).items():
        db.set_key(key, default)
    for key, default in EXTRA_DEFAULTS.items():
        db.set_key(key, default)
    for key, default in LIST_DEFAULTS.items():
        db.set_key(key, list(default))
    for key in ("TIME_FONT", "EDIT_MODE", "ACTION_TYPE", "ANTISPAMPV_TYPE"):
        db.set_key(key, None)
    await event.edit(text=_tx(event, "reset_done") + "\n\n" + _render(event, page), buttons=_buttons(event, chatid, page))

@client.Callback(data=r"^ClosePanel$")
async def closepanel(event):
    await event.edit(text=_tx(event, "closed"))
