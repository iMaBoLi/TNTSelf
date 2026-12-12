"""Centralized language preferences and translations for TNTSelf UI."""
from __future__ import annotations

from contextvars import ContextVar

_CURRENT_BOT_USER = ContextVar("tnt_current_bot_user", default=None)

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



BOT_TRANSLATIONS = {
    "👋 **Hello, {name}!**\n\nWelcome to the **TNT Self** manager bot.\n\n🆔 ID: `{user_id}`": "👋 **سلام {name}!**\n\nبه ربات مدیریتی **TNT Self** خوش آمدید.\n\n🆔 شناسه: `{user_id}`",
    "🆔 Your ID: `{user_id}`": "🆔 شناسه شما: `{user_id}`",
    "👋 **Hello, {name}!**\n\nWelcome to **TNT Self**.\n\n🆔 ID: `{user_id}`": "👋 **سلام {name}!**\n\nبه **TNT Self** خوش آمدید.\n\n🆔 شناسه: `{user_id}`",
    "🔐 **One quick step before you begin**": "🔐 **فقط یک مرحله تا شروع باقی مانده است**",
    "To unlock the manager, share your own Telegram phone number using the button below.\n\n🔒 Your number is stored securely in the bot database and is never accepted as typed text.": "برای فعال‌سازی ربات، شماره تلفن تلگرام خود را با دکمه زیر به اشتراک بگذارید.\n\n🔒 شماره در دیتابیس ربات ذخیره می‌شود و ارسال متنی آن پذیرفته نیست.",
    "To unlock the manager, share your own Telegram phone number using the button below.\n\n🔒 Your number is stored in the bot database. Typed phone numbers are not accepted.": "برای فعال‌سازی ربات، شماره تلفن تلگرام خود را با دکمه زیر به اشتراک بگذارید.\n\n🔒 شماره در دیتابیس ربات ذخیره می‌شود و ارسال متنی آن پذیرفته نیست.",
    "📱 Share my phone number": "📱 اشتراک‌گذاری شماره من",
    "⚠️ Please use the **Share my phone number** button. Typed phone numbers are not accepted.": "⚠️ لطفاً از دکمه **اشتراک‌گذاری شماره من** استفاده کنید. شماره متنی پذیرفته نمی‌شود.",
    "❌ Please share your own contact using the button below.": "❌ لطفاً مخاطب متعلق به حساب خودتان را با دکمه زیر ارسال کنید.",
    "✅ **Phone number verified and saved.**\n\nAll manager features are now available.": "✅ **شماره تلفن تأیید و ذخیره شد.**\n\nاکنون تمام بخش‌های ربات برای شما فعال است.",
    "🔐 **Access is locked.**\n\nSend /start and share your phone number with Telegram's contact button to unlock the bot.": "🔐 **دسترسی هنوز فعال نشده است.**\n\nدستور /start را ارسال کنید و شماره خود را با دکمه رسمی تلگرام به اشتراک بگذارید.",
    "🔐 Send /start in the private chat and share your phone using Telegram's contact button to unlock the bot.": "🔐 در گفت‌وگوی خصوصی دستور /start را بفرستید و شماره خود را با دکمه رسمی تلگرام به اشتراک بگذارید.",
    "🛠 **TNT Self Admin Panel**\n\nChoose an option below.": "🛠 **پنل مدیریت TNT Self**\n\nیکی از گزینه‌های زیر را انتخاب کنید.",
    "👤 **User data export is ready.**": "👤 **خروجی اطلاعات کاربران آماده است.**",
    "🗂 **Database export is ready.**": "🗂 **خروجی دیتابیس آماده است.**",
    "⭐ **Popular Commands:**\n\n{commands}": "⭐ **دستورات پرکاربرد:**\n\n{commands}",
    "📱 **To install Self, share your phone number using the button below.**\n\nYour phone number is used only to sign in to Telegram.": "📱 **برای نصب سلف‌بات، شماره تلفن خود را با دکمه زیر ارسال کنید.**\n\nشماره شما فقط برای ورود به تلگرام استفاده می‌شود.",
    "📱 **Connect your Telegram account**\n\nShare your own number with the button below, or type it manually in international format (example: +989121234567).\n\n🔒 Your number is used only to request a Telegram login code.": "📱 **اتصال حساب تلگرام**\n\nشماره خود را با دکمه زیر ارسال کنید یا آن را با فرمت بین‌المللی وارد کنید.\n\n🔒 شماره فقط برای دریافت کد ورود تلگرام استفاده می‌شود.",
    "❌ Please share your own phone number using Telegram’s contact button.": "❌ لطفاً شماره تلفن خودتان را با دکمه ارسال مخاطب تلگرام به اشتراک بگذارید.",
    "🔐 **A Telegram login code has been sent.**\n\nSend the code with or without spaces. Send /cancel to stop.": "🔐 **کد ورود تلگرام ارسال شد.**\n\nکد را با فاصله یا بدون فاصله بفرستید. برای لغو /cancel را ارسال کنید.",
    "🔒 **Two-step verification is enabled.**\nSend your 2FA password. Send /cancel to stop.": "🔒 **تأیید دومرحله‌ای فعال است.**\nرمز دومرحله‌ای خود را ارسال کنید. برای لغو /cancel را بفرستید.",
    "Installation cancelled.": "نصب لغو شد.",
    "The request timed out. Please start the installation again.": "مهلت درخواست به پایان رسید. لطفاً نصب را دوباره شروع کنید.",
    "This account is already active on the server.": "این حساب هم‌اکنون روی سرور فعال است.",
    "You need an active subscription before installing Self.": "برای نصب سلف‌بات ابتدا به اشتراک فعال نیاز دارید.",
    "✅ **Self has been installed successfully.**\n\nYour account is now ready to use.": "✅ **سلف‌بات با موفقیت نصب شد.**\n\nحساب شما آماده استفاده است.",
    "❌ **Installation failed.**\n\n{reason}": "❌ **نصب ناموفق بود.**\n\n{reason}",
    "⏳ Processing your request. Please wait...": "⏳ درخواست شما در حال پردازش است. لطفاً صبر کنید...",
    "Send the user’s numeric Telegram ID:": "شناسه عددی تلگرام کاربر را ارسال کنید:",
    "How many minutes should be added to user `{user_id}`?": "چند دقیقه به کاربر `{user_id}` اضافه شود؟",
    "How many minutes should be deducted from user `{user_id}`?": "چند دقیقه از کاربر `{user_id}` کم شود؟",
    "➕ **Add subscription time**\n\nUser ID: `{user_id}`\n\nSend the number of minutes. Multiplication is supported, e.g. `1440*5` = 5 days.\n\nSend /cancel to cancel.": "➕ **افزودن زمان اشتراک**\n\nشناسه کاربر: `{user_id}`\n\nمقدار را برحسب دقیقه ارسال کنید. امکان ضرب وجود دارد؛ مثلاً `1440*5` یعنی ۵ روز.\n\nبرای لغو /cancel را بفرستید.",
    "➖ **Reduce subscription time**\n\nUser ID: `{user_id}`\n\nSend the number of minutes. Multiplication is supported, e.g. `1440*5`.\n\nSend /cancel to cancel.": "➖ **کاهش زمان اشتراک**\n\nشناسه کاربر: `{user_id}`\n\nمقدار را برحسب دقیقه ارسال کنید. امکان ضرب وجود دارد؛ مثلاً `1440*5`.\n\nبرای لغو /cancel را بفرستید.",
    "⚠️ **Invalid time value**\n\nSend a positive number of minutes or a multiplication expression such as `1440*5`.\nExample: `60*24` = 1 day.": "⚠️ **مقدار زمان نامعتبر است**\n\nیک عدد مثبت برحسب دقیقه یا عبارت ضرب ارسال کنید؛ مانند `1440*5`.\nمثال: `60*24` یعنی یک روز.",
    "↩️ **Operation cancelled.**": "↩️ **عملیات لغو شد.**",
    "✅ **Subscription updated successfully**\n\n━━━━━━━━━━━━━━━━\n👤 **User:** `{user_id}`\n🕒 **New remaining time:**\n`{expire}`\n━━━━━━━━━━━━━━━━": "✅ **زمان اشتراک با موفقیت به‌روزرسانی شد**\n\n━━━━━━━━━━━━━━━━\n👤 **شناسه کاربر:** `{user_id}`\n🕒 **زمان باقی‌مانده جدید:**\n`{expire}`\n━━━━━━━━━━━━━━━━",
    "🎉 **Your subscription has been extended!**\n\n━━━━━━━━━━━━━━━━\n🕒 **Time remaining:**\n`{expire}`\n━━━━━━━━━━━━━━━━": "🎉 **اشتراک شما تمدید شد!**\n\n━━━━━━━━━━━━━━━━\n🕒 **زمان باقی‌مانده:**\n`{expire}`\n━━━━━━━━━━━━━━━━",
    "ℹ️ **Your subscription time has been adjusted.**\n\n━━━━━━━━━━━━━━━━\n🕒 **Time remaining:**\n`{expire}`\n━━━━━━━━━━━━━━━━": "ℹ️ **زمان اشتراک شما تغییر کرد.**\n\n━━━━━━━━━━━━━━━━\n🕒 **زمان باقی‌مانده:**\n`{expire}`\n━━━━━━━━━━━━━━━━",
    "👤 **User Management**\nID: `{user_id}`": "👤 **مدیریت کاربر**\nشناسه: `{user_id}`",
    "📊 **User Account Details**\nID: `{user_id}`": "📊 **جزئیات حساب کاربر**\nشناسه: `{user_id}`",
    "Invalid amount. Send a positive whole number.": "مقدار نامعتبر است. یک عدد صحیح مثبت ارسال کنید.",
    "Operation cancelled.": "عملیات لغو شد.",
    "Operation completed. Remaining time: `{expire}`": "عملیات انجام شد. زمان باقی‌مانده: `{expire}`",
    "No user session is stored for this account.": "برای این حساب سشن کاربری ذخیره نشده است.",
    "No custom bot session is stored for this account.": "برای این حساب سشن ربات اختصاصی ذخیره نشده است.",
    "Administrator access is required.": "دسترسی مدیر لازم است.",
    "For security, request this information in a private chat with the bot.": "برای حفظ امنیت، این اطلاعات را فقط در گفت‌وگوی خصوصی با ربات درخواست کنید.",
    "No data available.": "اطلاعاتی موجود نیست.",
    "This user’s Self session is not active.": "سشن سلف‌بات این کاربر فعال نیست.",
    "⚠️ **Your subscription has expired. Your self account has been removed.**": "⚠️ **اشتراک شما به پایان رسیده و سلف‌بات از سرور حذف شده است.**",
    "⏳ **Your subscription is running low:** `{expire}`": "⏳ **زمان اشتراک شما رو به پایان است:** `{expire}`",
    "⚠️ The Telegram session was disconnected or revoked. Self has been stopped; reinstall it to reconnect.": "⚠️ سشن تلگرام قطع یا باطل شده است. سلف‌بات متوقف شد؛ برای اتصال دوباره آن را نصب کنید.",
    "⏳ Reloading modules...": "⏳ در حال بارگذاری مجدد ماژول‌ها...",
    "✅ Modules reloaded successfully.": "✅ ماژول‌ها با موفقیت بارگذاری شدند.",
    "⚠️ Reload completed, but {count} module(s) failed. Details were sent to the log group.": "⚠️ بارگذاری مجدد انجام شد، اما {count} ماژول با خطا مواجه شدند. جزئیات به گروه گزارش ارسال شد.",
    "This action is restricted to administrators.": "این عملیات فقط برای مدیران مجاز است.",
    "🚫 You Are Not Access To The Bot!": "🚫 شما به این ربات دسترسی ندارید!",
    "🚫 This Button Is Not Created For You!": "🚫 این دکمه برای شما ساخته نشده است!",
    "🚫 This Is Not Working!": "🚫 این گزینه در دسترس نیست!",
    "🔐 User Session": "🔐 سشن کاربر",
    "🤖 Custom Bot Session": "🤖 سشن ربات اختصاصی",
    "⭐ Top Commands": "⭐ دستورات برتر",
    "🗂 User Database": "🗂 دیتابیس کاربر",
    "👥 Users & Sessions": "👥 کاربران و سشن‌ها",
    "🗂 Database Export": "🗂 خروجی دیتابیس",
    "⭐ Popular Commands": "⭐ دستورات پرکاربرد",
    "↩️ Back": "↩️ بازگشت",
    "Contact Admin 👤": "ارتباط با مدیر 👤",
    "Share Phone Number": "ارسال شماره تلفن",
    "📘 Help Center": "📘 مرکز راهنما",
    "💎 Plans & Pricing": "💎 پلن‌ها و قیمت‌ها",
    "🛒 Buy / Renew": "🛒 خرید / تمدید",
    "📊 Account Details": "📊 جزئیات حساب",
    "➕ Add Time": "➕ افزودن زمان",
    "➖ Remove Time": "➖ کاهش زمان",
    "🗑 Remove Self": "🗑 حذف سلف‌بات",
    "📦 Install / Start Self": "📦 نصب / راه‌اندازی سلف‌بات",
    "🟢 Self is Running": "🟢 سلف‌بات فعال است",
    "Self installation is available only in a private chat with the bot.": "نصب سلف‌بات فقط در گفت‌وگوی خصوصی با ربات امکان‌پذیر است.",
    "The phone number, login code, or password is invalid.": "شماره تلفن، کد ورود یا رمز عبور نامعتبر است.",
    "An internal error occurred. The administrator has been notified.": "خطای داخلی رخ داد. مدیر از این موضوع مطلع شده است.",
    "Category not found.": "دسته‌بندی پیدا نشد.",
    "Select a plugin:": "یک پلاگین را انتخاب کنید:",
    "Help for this plugin is currently unavailable.": "راهنمای این پلاگین در حال حاضر در دسترس نیست.",
    "No commands have been recorded yet.": "هنوز دستوری ثبت نشده است.",
    "This user’s Self session is not active.": "سشن سلف‌بات این کاربر فعال نیست.",
    "🗂 Self Database `{user_id}`": "🗂 دیتابیس سلف‌بات `{user_id}`",
    "⭐ Top Commands for User `{user_id}`": "⭐ دستورات برتر کاربر `{user_id}`",
    "Your subscription time has been increased.\n🕒 **Remaining:** {expire}": "زمان اشتراک شما افزایش یافت.\n🕒 **زمان باقی‌مانده:** {expire}",
    "Your subscription time has been decreased.\n🕒 **Remaining:** {expire}": "زمان اشتراک شما کاهش یافت.\n🕒 **زمان باقی‌مانده:** {expire}",
    "These settings belong to another user.": "این تنظیمات متعلق به کاربر دیگری است.",
    "Invalid time zone.": "منطقه زمانی نامعتبر است.",

    "🛒 **Buy or Renew Subscription**\\n\\nContact the administrator to purchase or renew your subscription.": "🛒 **خرید یا تمدید اشتراک**\\n\\nبرای خرید یا تمدید اشتراک با مدیر تماس بگیرید.",
    "💎 **TNT Self Subscription Plans**\\n\\nPrices and subscription periods may change. For the latest plans and to place an order, contact the administrator through the “Buy / Renew” section.": "💎 **پلن‌های اشتراک TNT Self**\\n\\nقیمت‌ها و مدت اشتراک ممکن است تغییر کنند. برای اطلاع از آخرین پلن‌ها و ثبت سفارش، از بخش «خرید / تمدید» با مدیر تماس بگیرید.",
    "🚀 **TNT Self**\\n\\nA Telegram account manager with a collection of useful plugins, tools, and settings.\\n\\nOpen the Help Center to explore available features and commands.": "🚀 **TNT Self**\\n\\nابزار مدیریت حساب تلگرام همراه با مجموعه‌ای از پلاگین‌ها، ابزارها و تنظیمات کاربردی.\\n\\nبرای مشاهده قابلیت‌ها و دستورها، مرکز راهنما را باز کنید.",
    "Self installation is available only in a private chat with the bot.": "نصب سلف‌بات فقط در گفت‌وگوی خصوصی با ربات امکان‌پذیر است.",
    "The phone number, login code, or password is invalid.": "شماره تلفن، کد ورود یا رمز عبور نامعتبر است.",
    "An internal error occurred. The administrator has been notified.": "خطای داخلی رخ داد. مدیر از این موضوع مطلع شده است.",
    "⏳ Reloading modules...": "⏳ در حال بارگذاری مجدد ماژول‌ها...",
    "⚠️ Reload completed, but {count} module(s) failed. Details were sent to the log group.": "⚠️ بارگذاری مجدد انجام شد، اما {count} ماژول با خطا مواجه شدند. جزئیات به گروه گزارش ارسال شد."


    "📦 **Install Self**\\n\\nChoose how you want to connect your Telegram account.": "📦 **نصب سلف‌بات**\\n\\nروش اتصال حساب تلگرام را انتخاب کنید.",
    "📱 Login with phone number": "📱 ورود با شماره تلفن",
    "🔐 Import an existing StringSession": "🔐 واردکردن سشن قبلی",
    "📎 Send your existing StringSession as a text file or paste it here.\\n\\nThe session must belong to the verified phone number on this account. Send /cancel to stop.": "📎 فایل متنی StringSession را ارسال کنید یا متن آن را اینجا بفرستید.\\n\\nسشن باید متعلق به شماره تلفن تأییدشده همین حساب باشد. برای لغو /cancel را ارسال کنید.",
    "❌ The session is invalid, unauthorized, or does not match your verified phone number.": "❌ سشن نامعتبر است، مجوز فعال ندارد یا با شماره تلفن تأییدشده شما مطابقت ندارد.",
    "❌ Send a text session file or paste a valid StringSession.": "❌ فایل متنی سشن را ارسال کنید یا یک StringSession معتبر وارد کنید.",
    "⚠️ **Your subscription has expired. Self has been stopped and removed from the server. Your Telegram session remains valid.**": "⚠️ **اشتراک شما به پایان رسید و سلف‌بات از سرور متوقف و حذف شد. نشست تلگرام شما همچنان معتبر است.**",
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


def current_bot_user():
    return _CURRENT_BOT_USER.get()


def set_current_bot_user(user_id):
    return _CURRENT_BOT_USER.set(int(user_id or 0))


def reset_current_bot_user(token):
    _CURRENT_BOT_USER.reset(token)


def localize_bot_text(value, user_id=None):
    if not isinstance(value, str):
        return value
    user_id = user_id if user_id is not None else _CURRENT_BOT_USER.get()
    if not user_id:
        return value
    from TNTSelf import client
    language = get_language("bot", user_id=user_id, global_db=client.DB)
    if language == "en":
        return value
    return BOT_TRANSLATIONS.get(value, value)


def localize_structure(value, user_id=None):
    if isinstance(value, dict):
        if "en" in value or "fa" in value:
            user_id = user_id if user_id is not None else _CURRENT_BOT_USER.get()
            from TNTSelf import client
            language = get_language("bot", user_id=user_id, global_db=client.DB) if user_id else "en"
            return localize_structure(value.get(language, value.get("en")), user_id)
        return {key: localize_structure(item, user_id) for key, item in value.items()}
    if isinstance(value, list):
        return [localize_structure(item, user_id) for item in value]
    return localize_bot_text(value, user_id)


def localize_event(event, user_id=None):
    """Translate text sent through manager-bot event methods when a catalog entry exists."""
    user_id = int(user_id or getattr(event, "sender_id", 0) or 0)
    for method_name in ("reply", "respond", "edit", "answer"):
        original = getattr(event, method_name, None)
        if not callable(original):
            continue

        async def wrapped(*args, _original=original, **kwargs):
            if args and isinstance(args[0], str):
                args = (localize_bot_text(args[0], user_id),) + args[1:]
            for key in ("message", "text"):
                if isinstance(kwargs.get(key), str):
                    kwargs[key] = localize_bot_text(kwargs[key], user_id)
            return await _original(*args, **kwargs)

        try:
            setattr(event, method_name, wrapped)
        except (AttributeError, TypeError):
            pass
    return event
