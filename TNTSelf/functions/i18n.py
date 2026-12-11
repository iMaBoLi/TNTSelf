"""Centralized language preferences and translations for TNTSelf UI."""
from __future__ import annotations

LANGUAGES = {"en": "🇬🇧 English", "fa": "🇮🇷 فارسی"}
DEFAULT_LANGUAGE = "en"

TEXTS = {
    "en": {
        "language_saved": "✅ **Language updated successfully.**",
        "language_title": "🌐 **Language Settings**",
        "language_bot": "🤖 Manager bot language",
        "language_self": "👤 Self account language",
        "language_default": "Default",
        "language_choose": "Choose the language for {target}:",
        "language_not_installed": "⚠️ This account does not have an active Self session.",
        "back": "↩️ Back",
        "settings_title": "⚙️ **TNT Self Settings**\n\nHello, {name}",
        "timezone_title": "🌐 **Default Time Zone**\n\nCurrent time zone: `{region}`",
        "timezone_saved": "✅ **Time Zone Updated**\n\n🌐 **Region:** `{region}`\n🕒 **Time Zone:** `{timezone}`",
    },
    "fa": {
        "language_saved": "✅ **زبان با موفقیت تغییر کرد.**",
        "language_title": "🌐 **تنظیمات زبان**",
        "language_bot": "🤖 زبان ربات مدیریتی",
        "language_self": "👤 زبان سلف‌بات",
        "language_default": "پیش‌فرض",
        "language_choose": "زبان {target} را انتخاب کنید:",
        "language_not_installed": "⚠️ برای این کاربر سلف‌بات فعالی نصب نشده است.",
        "back": "↩️ بازگشت",
        "settings_title": "⚙️ **تنظیمات TNT Self**\n\nسلام، {name}",
        "timezone_title": "🌐 **منطقه زمانی پیش‌فرض**\n\nمنطقه زمانی فعلی: `{region}`",
        "timezone_saved": "✅ **منطقه زمانی به‌روزرسانی شد**\n\n🌐 **منطقه:** `{region}`\n🕒 **منطقه زمانی:** `{timezone}`",
    },
}


def normalize_language(value):
    value = str(value or DEFAULT_LANGUAGE).lower().strip()
    return value if value in LANGUAGES else DEFAULT_LANGUAGE


def get_language(scope="bot", user_id=None, account_db=None, global_db=None):
    """Resolve language independently for manager bot and each Self account."""
    scope = "self" if scope == "self" else "bot"
    if scope == "self" and account_db is not None:
        selected = account_db.get_key("LANGUAGE")
        if selected:
            return normalize_language(selected)
    if scope == "bot" and user_id is not None and global_db is not None:
        selected = global_db.get_key(f"LANGUAGE_BOT_{int(user_id)}")
        if selected:
            return normalize_language(selected)
    if global_db is not None:
        selected = global_db.get_key("SELF_LANGUAGE" if scope == "self" else "BOT_LANGUAGE")
        if selected:
            return normalize_language(selected)
    return DEFAULT_LANGUAGE


def text(key, language="en", **values):
    language = normalize_language(language)
    template = TEXTS.get(language, TEXTS["en"]).get(key, TEXTS["en"].get(key, key))
    return template.format(**values)
