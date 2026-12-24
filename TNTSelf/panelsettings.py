"""Panel pages for the settings that plugins keep in the database.

Every entry reads and writes exactly the key its plugin uses, so the panel and the
text commands always show the same value. To add a setting, add one line to PAGES.
"""
from __future__ import annotations

import importlib

from TNTSelf import client

PRIVATE = "Private Chats Only"


def _mp():
    return importlib.import_module("TNTSelf.plugins.MainPanel")


def _th():
    return importlib.import_module("TNTSelf.panelthemes")


# ---------------------------------------------------------------- setting types
def _item(kind, label, key, **extra):
    return {"kind": kind, "label": label, "key": key, "path": (), **extra}


def _path(field):
    if field is None:
        return ()
    return field if isinstance(field, tuple) else (field,)


def T(label, key, default="OFF"):
    """A switch stored as "ON" / "OFF"."""
    return _item("onoff", label, key, default=default)


def B(label, key, field, default=False):
    """A boolean switch inside a settings dictionary."""
    return _item("bool", label, key, path=_path(field), default=default)


def C(label, key, options, default, field=None, also=()):
    """One value out of a list; every tap selects the next one."""
    options = [value if isinstance(value, tuple) else (value, str(value)) for value in options]
    return _item("cycle", label, key, path=_path(field), options=options, default=default, also=also)


def L(label, key, field=None, inverted=True):
    """Membership of the current chat in a list (an ignore list when inverted)."""
    return _item("chat", label, key, path=_path(field), inverted=inverted)


def G(label, name):
    """A Group Guard switch of the current group."""
    return _item("guard", label, "GUARD_CHATS", name=name)


def S(label, key, command, field=None, clear=True):
    """A text, key or template: shows whether it is set and which command sets it."""
    return _item("status", label, key, path=_path(field), command=command, clear=clear)


def N(label, key, command, field=None):
    """A list: shows how many items it has."""
    return _item("count", label, key, path=_path(field), command=command)


def _seconds(values):
    names = {0: "Off"}
    out = []
    for value in values:
        if value in names:
            out.append((value, names[value]))
        elif value % 3600 == 0:
            out.append((value, f"{value // 3600}h"))
        elif value % 60 == 0:
            out.append((value, f"{value // 60}m"))
        else:
            out.append((value, f"{value}s"))
    return out


def _onoff(label, key, field, default):
    return C(label, key, [("on", "On"), ("off", "Off")], default, field)


def _regions():
    zones = {}  # one entry per zone, so cycling never gets stuck on a repeated one
    for name, zone in client.functions.REGIONS.items():
        zones.setdefault(zone, name)
    return list(zones.items())


def _plugin_names(module, attr, fallback):
    try:
        names = getattr(importlib.import_module(f"TNTSelf.plugins.{module}"), attr)
    except Exception:
        return list(fallback)
    return list(names)


def _ai_services():
    try:
        from TNTSelf.functions import aihub
        names = [cmd for cmd, service in aihub.SERVICES.items() if isinstance(service, aihub.ChatService)]
    except Exception:
        names = []
    return [(None, "Auto")] + [(name, name) for name in names]


LANGS = [("fa", "Persian"), ("en", "English"), ("ar", "Arabic"), ("tr", "Turkish"), ("ru", "Russian"),
         ("de", "German"), ("fr", "French"), ("es", "Spanish")]
STT = [("fa-IR", "Persian"), ("en-US", "English"), ("ar-SA", "Arabic"), ("tr-TR", "Turkish"), ("ru-RU", "Russian"),
       ("de-DE", "German"), ("fr-FR", "French"), ("es-ES", "Spanish")]
TARGETS = [(None, "Auto")] + LANGS
MINUTES = [(n, f"{n}m") for n in (1, 2, 5, 10, 15, 30, 60)]
DEST = [("Bot", "Bot"), ("Realm", "Realm"), ("@here", "This Chat")]


PAGE_INFO = {
    11: ("Replies", "Automatic Answers For Private Messages And The AI Secretary"),
    12: ("Protection", "Deleted Messages, Group Guard, Spam And Spector"),
    13: ("Alerts", "Watcher, Alerts, Feeds And The Post Queue"),
    14: ("Voice & Language", "Voice To Text, Text To Voice, Translation And OCR"),
    15: ("AI", "Reply Suggestions And The Assistant Service"),
    16: ("Media", "Music, Voice Chat, Stickers, QR And Logo"),
    17: ("Web Shot", "Default Options Of Website Screenshots"),
    18: ("Time & Profile", "Name And Bio Rotators, Time Zone And Random Profile"),
    19: ("Reminders", "Prayer Times And Birthdays"),
    20: ("Chat Options", "Echo, Reactions, Similar Commands And Edit Modes"),
    21: ("Accounts & Keys", "What Is Set And Which Command Sets It"),
    22: ("Lists", "Size Of Every List And The Command That Fills It"),
    23: ("Channel Mirror", "Switches Of Every Mirror Route"),
}
PAGE_IDS = tuple(PAGE_INFO)


MAX_ROUTES = 10  # Telegram allows about 100 buttons under one message


def _mirror_sections(routes):
    sections = []
    for index, route in enumerate(routes[:MAX_ROUTES]):
        title = f"#{index + 1} {route.get('from')} → {route.get('to')}"[:40]
        items = [
            B("Mirror", "MIRROR", "on", True), B("No Links", "MIRROR", "nolinks"),
            C("Mode", "MIRROR", ["Copy", "Forward"], "Copy", "mode"),
            C("Media", "MIRROR", ["All", "Text", "Media"], "All", "media"),
            C("Translate", "MIRROR", [(None, "Off")] + LANGS, None, "translate"),
        ]
        sections.append((title, [{**item, "route": index} for item in items]))
    return sections or [("Mirror", [N("Mirrors", "MIRROR", "MirrorAdd <Source>")])]


def pages(routes=()):
    """id -> sections. Built per call because some choices are loaded late."""
    return {
        11: [
            ("Monshi", [
                T("Pv Monshi", "MONSHIPV_MODE"), T("Offline Monshi", "OFFLINEMONSHI_MODE"),
                S("Monshi Message", "MONSHIPV_MESSAGE", "SetMonshiPv (Reply)"),
                S("Offline Message", "OFFLINEMONSHI_MESSAGE", "SetOfflineMonshi (Reply)"),
                C("Auto Answer Sleep", "AUTO_SLEEP", _seconds((60, 300, 600, 1800, 3600, 21600)), 600),
                S("Auto Message", "AUTO_MESSAGE", "SetAuto (Reply)"),
            ]),
            ("Secretary", [
                B("Secretary", "SECRETARY", "on"),
                C("Answer Mode", "SECRETARY", ["Offline", "Always"], "Offline", "mode"),
                C("Answer To", "SECRETARY", ["All", "Contacts"], "All", "who"),
                C("Delay", "SECRETARY", _seconds((0, 10, 30, 60, 300, 900)), 30, "delay"),
                C("Hourly Limit", "SECRETARY", [1, 3, 5, 10, 20, 50], 5, "limit"),
                B("Robot Sign", "SECRETARY", "mark", True), B("Report", "SECRETARY", "report", True),
                L("This Chat", "SECRETARY", "ignored"),
                S("Style", "SECRETARY", "SecretaryStyle <Text>", "style"),
                S("Information", "SECRETARY", "SecretaryInfo <Text>", "info"),
            ]),
        ],
        12: [
            ("Anti Delete", [
                B("Anti Delete", "ANTIDELETE", "on"), B("Save Media", "ANTIDELETE", "media", True),
                C("File Limit", "ANTIDELETE", [(n, f"{n} MB") for n in (5, 10, 20, 50, 100, 200)], 20, "size"),
                L("This Chat", "ANTIDELETE", "ignored"),
            ]),
            ("Group Guard", [G("Guard", "on"), G("Link Lock", "link")]),
            ("Limits", [
                C("Spam Pv Limit", "ANTISPAM_LIMIT", [3, 5, 7, 10, 15, 20], 5),
                C("Enemy Sleep", "ENEMY_SLEEP", _seconds((0, 2, 5, 10, 30, 60)), 0),
                C("Auto Delete After", "AUTODELETE_SLEEP", _seconds((30, 60, 300, 600, 3600, 21600)), 600),
                T("Spector Pause", "SPECTOR_PAUSE"),
                S("Spam Message", "ANTISPAM_MEDIA", "SetAntiSpam (Reply)"),
                S("Warn Message", "ANTISPAMWARN_MEDIA", "SetAntiSpamWarn (Reply)"),
            ]),
        ],
        13: [
            ("Watch", [
                B("Watch", "WATCH", "on", True), B("Whole Word", "WATCH", "whole"),
                C("Scope", "WATCH", ["All", "Groups", "Channels", "Private"], "All", "scope"),
                C("Send To", "WATCH", DEST, "Bot", "dest"),
                C("Cooldown", "WATCH", _seconds((0, 30, 60, 300, 900, 3600)), 30, "cooldown"),
                C("Quiet Hours", "WATCH", [(None, "Off"), ([23, 7], "23-07"), ([0, 8], "00-08"), ([13, 16], "13-16")],
                  None, "quiet"),
                L("This Chat", "WATCH", "ignored"),
            ]),
            ("Feed", [
                B("Feed", "FEEDS", "on", True),
                C("Check Every", "FEEDS", [(5, "5m"), (15, "15m"), (30, "30m"), (60, "1h"), (180, "3h"), (360, "6h")],
                  15, "sleep"),
            ]),
            ("Login Alert", [B("Login Alert", "LOGIN_ALERT", "on")]),
            ("Post Queue", [
                B("Post Queue", "POST_QUEUE", "on", True),
                C("Post Every", "POST_QUEUE", [(15, "15m"), (30, "30m"), (60, "1h"), (180, "3h"), (360, "6h"), (720, "12h"),
                                               (1440, "24h")], 60, "sleep"),
            ]),
            ("Price Alert", [
                C("Send To", "PRICE_ALERTS", DEST, "Bot", "dest"),
                C("Price Report", "PRICE_ALERTS", [(0, "Off"), (1, "1h"), (3, "3h"), (6, "6h"), (12, "12h"), (24, "24h")],
                  0, "report", also=((("reported",), 0),)),
            ]),
        ],
        14: [
            ("Auto Voice", [
                B("Auto Voice", "AUTOVOICE", "on"), B("Reply In Chat", "AUTOVOICE", "reply"),
                L("This Chat", "AUTOVOICE", "ignored"),
            ]),
            ("Languages", [
                C("Voice Language", "STT_LANG", STT, "fa-IR"),
                C("Translate Voice", "TVOICE_TARGET", TARGETS, None),
                C("Dub", "DUB_TARGET", TARGETS, None),
                C("OCR", "OCR_LANG", [("fas+eng", "Fa + En"), ("fas", "Persian"), ("eng", "English"), ("ara", "Arabic")],
                  "fas+eng"),
            ]),
            ("Text To Voice", [
                C("Gender", "TTS_DEFAULTS", [("female", "Female"), ("male", "Male")], "female", "gender"),
                C("Format", "TTS_DEFAULTS", [("voice", "Voice"), ("mp3", "Mp3")], "voice", "format"),
                C("Rate", "TTS_DEFAULTS", [-50, -25, 0, 25, 50, 100], 0, "rate"),
                C("Pitch", "TTS_DEFAULTS", [-50, -25, 0, 25, 50], 0, "pitch"),
                C("Volume", "TTS_DEFAULTS", [-50, -25, 0, 25, 50], 0, "volume"),
                S("Voice Name", "TTS_DEFAULTS", "TTSSet voice <Name>", "voice", clear=True),
            ]),
            ("Auto Translate", [
                C("Language", "AUTOTR_LANG", LANGS, "fa"),
                C("Style", "AUTOTR_STYLE", [("REPLACE", "Replace"), ("BOTH", "Both")], "REPLACE"),
                L("This Chat", "AUTOTR_IGNORE"),
            ]),
        ],
        15: [
            ("Suggest", [
                C("Show In", "SUGGEST", [("Realm", "Realm"), ("Here", "Same Chat")], "Realm", "show"),
                C("Context", "SUGGEST", [0, 4, 8, 15, 30], 8, "context"),
                C("Language", "SUGGEST", [("Auto", "Auto"), ("Fa", "Persian"), ("En", "English")], "Auto", "lang"),
                B("Emoji", "SUGGEST", "emoji", True),
                S("Style", "SUGGEST", "SuggestStyle <Text>", "style"),
            ]),
            ("Assistant", [C("AI Service", "AI_ASSIST", _ai_services(), None)]),
        ],
        16: [
            ("Music & Voice Chat", [
                C("Music Quality", "MUSIC_QUALITY", [128, 192, 320], 320),
                C("VC Quality", "VC_QUALITY", [(360, "360p"), (480, "480p"), (720, "720p")], 480),
                L("VC Public Here", "VC_PUBLIC", inverted=False),
                L("VC Autoplay Here", "VC_AUTOPLAY", inverted=False),
            ]),
            ("Style", [
                C("Export Theme", "EXPORT_THEME",
                  _plugin_names("ExportChat", "THEMES", ["telegram", "night"]), "telegram"),
                C("Quote Theme", "QUOTE_THEME",
                  _plugin_names("QuoteSticker", "THEMES", ["night", "light"]) + ["random"], "night"),
                C("Wrapped Theme", "WRAPPED_THEME", _plugin_names("Wrapped", "THEMES", ["Night"]), "Night"),
                C("QR Colors", "QR_COLORS", [(None, "Black / White"), (["white", "black"], "White / Black"),
                                             (["navy", "white"], "Navy / White"), (["darkgreen", "white"], "Green / White"),
                                             (["darkred", "white"], "Red / White")], None),
                C("Logo Opacity", "LOGO_OPACITY", [(n, f"{n}%") for n in (25, 50, 75, 100)], 100),
                C("Logo Margin", "LOGO_MARGIN", [0, 10, 20, 40, 80, 150], 20),
            ]),
            ("Files", [
                S("Logo", "LOGO_FILE", "SetLogo (Reply)", clear=False),
                S("File Cover", "FILE_COVER", "SetCover (Reply)", clear=False),
                S("RmBg Background", "RMBG_BACK", "SetRmBgBack (Reply)"),
            ]),
        ],
        17: [
            ("Screenshot", [
                C("Width", "SS_DEFAULTS", [720, 1280, 1920, 2560, 3840], 1920, "width"),
                C("Height", "SS_DEFAULTS", [720, 1080, 1440, 2160, 4000], 1080, "height"),
                C("Scale", "SS_DEFAULTS", [1, 2, 3], 2, "scale"),
                C("Delay", "SS_DEFAULTS", _seconds((0, 1, 3, 5, 10, 15)), 0, "delay"),
                C("Format", "SS_DEFAULTS", ["png", "jpg", "webp"], "png", "format"),
                C("Send As", "SS_DEFAULTS", [("document", "Document"), ("photo", "Photo")], "document", "mode"),
                _onoff("Dark", "SS_DEFAULTS", "dark", "off"),
                _onoff("Clean Page", "SS_DEFAULTS", "clean", "off"),
            ]),
        ],
        18: [
            (kind.title() + " Time", [
                C(f"{kind.title()} Every", "TIMEMANAGE", MINUTES, 1 if kind == "name" else 5, (kind, "interval"),
                  also=(((kind, "next"), 0),)),
                C(f"{kind.title()} Order", "TIMEMANAGE", [("random", "Random"), ("order", "In Order")], "random",
                  (kind, "order"), also=(((kind, "index"), -1),)),
            ]) for kind in ("name", "bio")
        ] + [
            ("General", [
                C("Quiet Hours", "TIMEMANAGE", [(None, "Off"), ([23, 7], "23-07"), ([0, 8], "00-08"), ([1, 9], "01-09")],
                  None, "quiet"),
                C("Rotator Zone", "TIMEMANAGE", [(None, "Default")] + _regions(), None, "tz"),
                _item("region", "Time Zone", "SETTING", options=_regions(), default="Asia/Tehran",
                      path=("DEFAULT_REGION",)),
                C("Random Profile", "RANDPROF_EVERY", [(5, "5m"), (15, "15m"), (30, "30m"), (60, "1h"), (360, "6h"),
                                                       (1440, "24h")], 60),
            ]),
        ],
        19: [
            ("Prayer Times", [
                _item("azan", "Reminders Here", "AZAN_CHAT"),
                C("Early", "AZAN_BEFORE", [(n, f"{n}m") for n in (0, 5, 10, 15, 30)], 0),
                *[_item("pick", name, "AZAN_PICK", name=name)
                  for name in ("Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha")],
                S("City", "AZAN_CITY", "AzanSet <City>", clear=False),
            ]),
            ("Birthdays", [
                C("Send Time", "BIRTHDAY_TIME", ["00:00", "08:00", "09:00", "12:00", "18:00", "21:00"], "09:00"),
                C("Remind Before", "BIRTHDAY_BEFORE", [(n, f"{n} Days") for n in (0, 1, 2, 3, 7)], 1),
                S("Greeting", "BIRTHDAY_MSG", "BirthdayMsg <Text>"),
                N("Birthdays", "BIRTHDAYS", "AddBirthday <Date> <Name>"),
            ]),
        ],
        20: [
            ("Echo", [
                T("Echo", "ECHO_MODE", "ON"),
                C("Echo Sleep", "ECHO_SLEEP", _seconds((0, 2, 5, 15, 60)), 0),
                N("Echo Users", "ECHO_USERS", "AddEcho (Reply)"),
            ]),
            ("Reaction", [C("Reaction Emoji", "REACTION_EMOJI",
                            [("random", "Random"), "👍", "❤", "🔥", "😁", "🤔", "👏"], "random")]),
            ("Similar Commands", [
                T("Suggestions", "SIMILAR_SUGGEST"),
                C("Auto Delete", "SIMILAR_DELETE", _seconds((0, 10, 30, 60, 300)), 0),
                L("This Chat", "SIMILAR_IGNORE"),
            ]),
            ("Edit Modes", [L("This Chat", "EDITMODE_IGNORE")]),
            ("Tag All", [
                C("Tag Count", "TAGALL", [1, 3, 5, 8, 10], 5, "count"),
                C("Tag Sleep", "TAGALL", _seconds((1, 3, 5, 10, 30, 60)), 3, "sleep"),
            ]),
        ],
        21: [
            ("Chats", [
                _item("realm", "Realm Chat", "REALM_CHAT", command="SetRealm"),
                S("BackUp Channel", "BACKUP_CH", "SetBackUp (In The Channel)", clear=False),
                S("Custom Bot", "BOTSESSION", "SetBot <Token>", clear=False),
            ]),
            ("Keys", [
                S("Pixabay", "PIXABAY_APIKEY", "SetPixabayKey <Key>"),
                S("Unsplash", "UNSPLASH_APIKEY", "SetUnsplashKey <Key>"),
                S("Spotify", "SPOTIFY_KEY", "SetSpotifyKey <ClientId>|<ClientSecret>"),
                S("Dropbox", "DROPBOX_TOKEN", "SetUPKey Dropbox <Token>"),
                S("Mega", "MEGA_ACCOUNT", "SetMega <Email>:<Password>"),
                S("Instagram", "INSTAGRAM_SESSION", "INLogin <SessionId>"),
            ]),
            ("Texts", [
                S("Sign Text", "SIGN_TEXT", "SetSign <Text>"),
                S("Edit Emojis", "EDIT_EMOJIS", "SetEmoji <Emoji1>-<Emoji2>"),
                S("Love Message", "LOVE_MESSAGE", "SetLove (Reply)"),
                S("Bank Card", "BANK_CARD", "SetCard '<Number>' <Name>"),
            ]),
        ],
        22: [
            ("People", [
                N("White List", "WHITE_LIST", "AddWhite"), N("Black List", "BLACK_LIST", "AddBlack"),
                N("Enemies", "ENEMY_LIST", "AddEnemy"), N("Love", "LOVE_LIST", "AddLove"),
                N("Muted Pv", "MUTEPV_USERS", "AddMutePv"), N("Auto Chats", "AUTO_CHATS", "AddAuto"),
            ]),
            ("Contents", [
                N("Quicks", "QUICK_LIST", "AddQuick"), N("Saved", "SAVED_LIST", "Save"),
                N("Fosh", "FOSH_LIST", "AddFosh <Text>"), N("Filter Words", "FILTERPV_WORDS", "AddFilterPv <Word>"),
                N("Repeat", "REPEAT_LIST", "NewRepeat <Text>"), N("Names", "NAME_LIST", "NewName <Text>"),
                N("Bios", "BIO_LIST", "NewBio <Text>"), N("Timers", "TIMER_LIST", "NewTimer <Name>"),
                N("Untils", "UNTIL_LIST", "NewUntil"), N("Love Times", "LOVETIME_LIST", "AddLoveTime <Time>"),
                N("Smart Edits", "SMEDIT_MESSAGES", "AddSmartEdit"),
            ]),
            ("Templates And Rules", [
                N("Welcome", "WELCOME_CHATS", "SetWelcome"), N("Goodbye", "GOODBY_CHATS", "SetGoodby"),
                N("Comment", "COMMENT_CHATS", "SetComment"), N("Channel Sign", "CHSIGN_CHATS", "SetChSign"),
                N("Mirrors", "MIRROR", "MirrorAdd <Source>"),
                N("Watch Words", "WATCH", "Watch <Word>", "words"),
                N("Price Alerts", "PRICE_ALERTS", "Alert <Asset> <Price>", "items"),
                N("Feeds", "FEEDS", "AddFeed <Url>", "items"),
                N("Queued Posts", "POST_QUEUE", "QueueAdd (Reply)", "items"),
                N("Phone Alerts", "PHONE_ALERTS", "PhoneAlert <Model>/<Price>"),
                N("Budgets", "LEDGER_BUDGET", "Budget <Category> <Amount>"),
            ]),
            ("Spector", [
                N(spec.replace("_", " ").title(), f"SPECTOR_{spec}", "Spector (Reply)")
                for spec in ("SEND_MESSAGE", "EDIT_MESSAGE", "STATUS", "ACTION", "READ_PV", "JOIN_GROUPS", "LEAVE_GROUPS")
            ]),
        ],
        23: _mirror_sections(routes),
    }


# ---------------------------------------------------------------- storage
def _store(event, item):
    """The database and key of a setting (the panel time zone lives in the bot database)."""
    if item["kind"] == "region":
        owner = int(getattr(event, "sender_id", 0) or 0)
        return client.DB, f"SETTING_{owner}"
    return _mp()._db(event), item["key"]


def _read(event, item, missing=None):
    db, key = _store(event, item)
    value = db.get_key(key)
    if "route" in item:
        value = value[item["route"]] if value and item["route"] < len(value) else None
    for part in item["path"]:
        value = value.get(part) if isinstance(value, dict) else None
    return missing if value is None else value


def _set_path(data, path, value):
    data = dict(data) if isinstance(data, dict) else {}
    if len(path) > 1:
        data[path[0]] = _set_path(data.get(path[0]), path[1:], value)
    elif value is None:
        data.pop(path[0], None)
    else:
        data[path[0]] = value
    return data


def _write(event, item, value, path=None):
    db, key = _store(event, item)
    path = item["path"] if path is None else path
    if "route" in item:  # Mirror reads every field directly, so an empty one stays as None
        routes = db.get_key(key) or []
        if item["route"] < len(routes):
            routes[item["route"]] = {**routes[item["route"]], path[0]: value}
            db.set_key(key, routes)
    elif path:
        db.set_key(key, _set_path(db.get_key(key), path, value))
    elif value is None:
        db.del_key(key)
    else:
        db.set_key(key, value)


def _routes(event):
    return _mp()._db(event).get_key("MIRROR") or []


def _list_of(value):
    return list(value) if isinstance(value, (list, tuple)) else []


def _state(event, item, chatid):
    """True / False for switches."""
    kind = item["kind"]
    if kind in ("onoff", "bool"):
        value = _read(event, item, item["default"])
        return value == "ON" if kind == "onoff" else bool(value)
    if kind == "chat":
        inside = chatid in _list_of(_read(event, item))
        return inside != item["inverted"]
    if kind == "guard":
        chats = _read(event, item, {})
        return bool((chats.get(str(chatid)) or {}).get(item["name"]))
    if kind == "azan":
        return _read(event, item) is not None
    if kind == "pick":
        return item["name"] in _read(event, item, ["Fajr", "Dhuhr", "Maghrib"])
    raise ValueError(kind)


def _current(event, item, chatid):
    """Index of the stored value in the options, or None for a custom value."""
    value = _read(event, item, item["default"])
    for index, (option, _) in enumerate(item["options"]):
        if option == value or (option == "@here" and value == chatid):
            return index
        if option is not None and not isinstance(option, list) and str(option) == str(value):
            return index
    return None


def _shown(event, item, chatid):
    index = _current(event, item, chatid)
    if index is not None:
        return item["options"][index][1]
    value = _read(event, item, item["default"])
    if isinstance(value, list):
        return "-".join(map(str, value))
    return "Other Chat" if item["path"] == ("dest",) else str(value)


# ---------------------------------------------------------------- buttons
def _button(event, item, chatid, page, address):
    mp = _mp()
    kind, label = item["kind"], item["label"]
    tail = f"{address}:{chatid}:{page}"
    if kind in ("onoff", "bool", "chat", "guard", "azan", "pick"):
        return mp._button(event, _th().fmt_label(event, label, _state(event, item, chatid)), f"Tog:{tail}")
    if kind in ("cycle", "region"):
        return mp._button(event, f"{label}: {_shown(event, item, chatid)}", f"Cyc:{tail}")
    if kind == "count":
        value = _read(event, item)
        size = len(value) if isinstance(value, (list, dict)) else int(bool(value))
        return mp._button(event, f"{label}: {size}", f"Info:{tail}")
    value = _read(event, item)
    return mp._button(event, f"{label}: {'Set' if value else 'Not Set'}", f"Info:{tail}")


def rows(event, chatid, page):
    mp = _mp()
    sections = pages(_routes(event))[page]
    out = []
    for section, (title, items) in enumerate(sections):
        if section:
            out.append(_th().divider(event))
        out.append([mp._button(event, _th().fmt_section(event, title), "Empty")])
        buttons = [_button(event, item, chatid, page, f"{page}.{section}.{number}")
                   for number, item in enumerate(items)]
        out += mp._chunks(buttons, 2)
    if page == 21:
        out.append([mp._button(event, "Telegram Privacy", f"Privacy:{chatid}:{page}")])
    return out


def _find(event, address):
    try:
        page, section, number = (int(part) for part in address.split("."))
        return pages(_routes(event))[page][section][1][number]
    except (KeyError, IndexError, ValueError):
        return None


# ---------------------------------------------------------------- changes
def _toggle(event, item, chatid):
    kind, on = item["kind"], not _state(event, item, chatid)
    if kind == "onoff":
        _write(event, item, "ON" if on else "OFF")
    elif kind == "bool":
        _write(event, item, on)
    elif kind == "chat":
        chats = [chat for chat in _list_of(_read(event, item)) if chat != chatid]
        if on != item["inverted"]:
            chats.append(chatid)
        _write(event, item, chats)
    elif kind == "guard":
        chats = dict(_read(event, item, {}))
        chats[str(chatid)] = {**(chats.get(str(chatid)) or {}), item["name"]: on}
        _write(event, item, chats)
    elif kind == "azan":
        _write(event, item, chatid if on else None)
    elif kind == "pick":
        picked = [name for name in _read(event, item, ["Fajr", "Dhuhr", "Maghrib"]) if name != item["name"]]
        if on:
            picked.append(item["name"])
        if not picked:
            return None
        _write(event, item, picked)
    return on


def _cycle(event, item, chatid):
    index = _current(event, item, chatid)
    value, shown = item["options"][0 if index is None else (index + 1) % len(item["options"])]
    _write(event, item, chatid if value == "@here" else value)
    for path, extra in item.get("also", ()):
        _write(event, item, extra, path)
    return shown


async def _redraw(event, chatid, page, headline, active=True):
    mp = _mp()
    notice = _th().notice(event, headline, "", active)
    await event.edit(text=mp._fx(event, notice) + "\n\n" + mp._render(event, page),
                     buttons=mp._buttons(event, chatid, page))


@client.Callback(data=r"^TP:(\d+):(Tog|Cyc):([\d.]+):(-?\d+):(\d+)$")
async def change_setting(event):
    action, address = event.data_match.group(2).decode(), event.data_match.group(3).decode()
    chatid, page = int(event.data_match.group(4)), int(event.data_match.group(5))
    item = _find(event, address)
    if not item:
        return await event.answer(_mp()._tx("not_found"), alert=True)
    if item["kind"] == "guard" and chatid > 0:
        return await event.answer("Open The Panel In A Group For This Setting.", alert=True)
    if item["kind"] == "azan" and not _mp()._db(event).get_key("AZAN_CITY"):
        return await event.answer(f"First Save Your City: {client.CMD}AzanSet <City>", alert=True)
    if action == "Tog":
        on = _toggle(event, item, chatid)
        if on is None:
            return await event.answer("At Least One Time Must Stay On.", alert=True)
        return await _redraw(event, chatid, page, f"**{item['label']}** Is Now **{'ON' if on else 'OFF'}**", on)
    shown = _cycle(event, item, chatid)
    await _redraw(event, chatid, page, f"**{item['label']}** Is Now Set To **{shown}**")


@client.Callback(data=r"^TP:(\d+):Info:([\d.]+):(-?\d+):(\d+)$")
async def setting_info(event):
    address = event.data_match.group(2).decode()
    chatid, page = int(event.data_match.group(3)), int(event.data_match.group(4))
    item = _find(event, address)
    if not item:
        return await event.answer(_mp()._tx("not_found"), alert=True)
    command = client.CMD + item["command"]
    if item["kind"] == "count" or not item.get("clear") or not _read(event, item):
        return await event.answer(f"{item['label']}\n\nCommand: {command}"[:200], alert=True)
    mp = _mp()
    buttons = mp._inline_only([[mp._button(event, "Clear", f"Clear:{address}:{chatid}:{page}"),
                                mp._button(event, mp._tx("back"), f"Page:{chatid}:{page}")]], event)
    await event.edit(text=mp._fx(event, f"**{item['label']}** Is Set.\n\nChange It With `{command}`"), buttons=buttons)


@client.Callback(data=r"^TP:(\d+):Clear:([\d.]+):(-?\d+):(\d+)$")
async def clear_setting(event):
    item = _find(event, event.data_match.group(2).decode())
    chatid, page = int(event.data_match.group(3)), int(event.data_match.group(4))
    if not item or not item.get("clear"):
        return await event.answer(_mp()._tx("not_found"), alert=True)
    _write(event, item, None)
    await _redraw(event, chatid, page, f"**{item['label']}** Was Cleared", False)


@client.Callback(data=r"^TP:(\d+):Realm:(-?\d+):(\d+)$")
async def set_realm(event):
    chatid, page = int(event.data_match.group(2)), int(event.data_match.group(3))
    if chatid > 0:
        return await event.answer("Open The Panel In A Group For This Setting.", alert=True)
    mp = _mp()
    mp._db(event).set_key("REALM_CHAT", chatid)
    mp._account(event).REALM = chatid
    await _redraw(event, chatid, page, "This Chat Is Saved As **Realm Chat**")


@client.Callback(data=r"^TP:(\d+):Privacy:(-?\d+):(\d+)$")
async def privacy_page(event):
    chatid, page = int(event.data_match.group(2)), int(event.data_match.group(3))
    privacy = importlib.import_module("TNTSelf.plugins.Privacy")
    buttons = await privacy.main_buttons(event)
    buttons.insert(-1, [_mp()._button(event, _mp()._tx("back"), f"Page:{chatid}:{page}")])
    await event.edit(text=client.getstrings(privacy.STRINGS)["menu"], buttons=buttons)


# ---------------------------------------------------------------- backup, reset, view
_VALUE_KINDS = ("onoff", "bool", "cycle")


def _value_items():
    """Every global value; per-route settings are left out because route numbers change."""
    return [(title, item) for sections in pages().values() for title, items in sections
            for item in items if item["kind"] in _VALUE_KINDS]


def dump(event):
    """Stored values only, as [key, path, value], for snapshots."""
    return [[item["key"], list(item["path"]), _read(event, item)] for _, item in _value_items()]


def restore(event, data):
    """Put back a ``dump``; settings that were unset return to their defaults."""
    saved = {(key, tuple(path)): value for key, path, value in data or []}
    for _, item in _value_items():
        mark = (item["key"], item["path"])
        if mark in saved:
            _write(event, item, saved[mark])


def reset(event):
    for _, item in _value_items():
        if _read(event, item) is not None:
            _write(event, item, None)


def summary(event, chatid):
    lines = []
    for title, item in _value_items():
        if item["kind"] == "cycle":
            value = _shown(event, item, chatid)
        else:
            value = "ON" if _state(event, item, chatid) else "OFF"
        lines.append(f"• {title} / {item['label']}: {value}")
    return lines
