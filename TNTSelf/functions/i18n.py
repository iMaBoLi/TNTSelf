"""Centralized language preferences and translations for TNTSelf UI.

All texts live in ``TNTSelf/locales`` (en.json, fa.json and legacy_bot_fa.json).
"""
from __future__ import annotations

import json
import os
import re
from contextvars import ContextVar
from pathlib import Path

_CURRENT_BOT_USER = ContextVar("tnt_current_bot_user", default=None)

LOCALES_DIR = Path(__file__).resolve().parent.parent / "locales"
LANGUAGES = {"en": "🇬🇧 English", "fa": "🇮🇷 فارسی"}
FALLBACK_LANGUAGE = "en"
_PLACEHOLDER = re.compile(r"\{(\w*)\}")


def _default_language():
    value = str(os.getenv("DEFAULT_LANGUAGE", FALLBACK_LANGUAGE)).lower().strip()
    return value if value in LANGUAGES else FALLBACK_LANGUAGE


DEFAULT_LANGUAGE = _default_language()


class TranslationManager:
    """Loads locales/<lang>.json and resolves keys with fallback + validation."""

    def __init__(self, directory=LOCALES_DIR):
        self.directory = Path(directory)
        self.texts = {}
        self.legacy = {}
        self.missing = set()
        self.reload()

    def reload(self):
        self.texts = {
            lang: json.loads((self.directory / f"{lang}.json").read_text(encoding="utf-8"))
            for lang in LANGUAGES
        }
        legacy = self.directory / "legacy_bot_fa.json"
        self.legacy = json.loads(legacy.read_text(encoding="utf-8")) if legacy.is_file() else {}

    def get(self, key, language=None, **values):
        language = normalize_language(language)
        template = self.texts[language].get(key)
        if template is None:
            template = self.texts[FALLBACK_LANGUAGE].get(key)
        if template is None:
            self.missing.add(key)  # invalid/unknown key detection
            return key
        try:
            return template.format(**values)
        except (KeyError, IndexError):
            return template

    def validate(self):
        """Return a list of problems: key parity, placeholder parity, empty values."""
        problems = []
        base, other = self.texts["en"], self.texts["fa"]
        for key in sorted(set(base) ^ set(other)):
            problems.append(f"key '{key}' exists only in {'en' if key in base else 'fa'}")
        for key in sorted(set(base) & set(other)):
            if not base[key].strip() or not other[key].strip():
                problems.append(f"key '{key}' has an empty value")
            if sorted(_PLACEHOLDER.findall(base[key])) != sorted(_PLACEHOLDER.findall(other[key])):
                problems.append(f"key '{key}' placeholders differ between en and fa")
        for source, target in self.legacy.items():
            if sorted(_PLACEHOLDER.findall(source)) != sorted(_PLACEHOLDER.findall(target)):
                problems.append(f"legacy text placeholders differ: {source[:40]!r}")
        return problems


MANAGER = TranslationManager()
TEXTS = MANAGER.texts
BOT_TRANSLATIONS = MANAGER.legacy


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


def text(key, language=None, **values):
    return MANAGER.get(key, language, **values)


def set_language(db, scope, language, user_id=None):
    """Persist a language choice. Returns the normalized language."""
    language = normalize_language(language)
    if scope == "self":
        db.set_key("LANGUAGE", language)
    elif user_id is not None:
        db.set_key(f"LANGUAGE_BOT_{int(user_id)}", language)
    else:
        db.set_key("BOT_LANGUAGE", language)
    return language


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


# Plugin-owned catalogs: locals/farsi/farsi1.json and locals/english/english1.json.
_PLUGIN_CATALOG_CACHE = {}

def plugin_text(namespace, key, language=None, default=None, **values):
    """Resolve plugin UI text from numbered language catalogs with safe fallback."""
    language = normalize_language(language)
    language_dir = "farsi" if language == "fa" else "english"
    fallback_dir = "english"
    def lookup(folder):
        directory = LOCALES_DIR.parent / "locals" / folder
        if not directory.is_dir():
            return None
        import glob
        pattern = "farsi*.json" if folder == "farsi" else "english*.json"
        files = glob.glob(str(directory / pattern))
        files.sort(key=lambda item: int(Path(item).stem.replace(folder, "") or 0))
        for filename in files:
            cache_key = (filename, os.path.getmtime(filename))
            catalog = _PLUGIN_CATALOG_CACHE.get(cache_key)
            if catalog is None:
                try:
                    catalog = json.loads(Path(filename).read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                _PLUGIN_CATALOG_CACHE[cache_key] = catalog
            section = catalog.get(namespace, {})
            if key in section:
                return section[key]
        return None
    template = lookup(language_dir)
    if template is None and language != "en":
        template = lookup(fallback_dir)
    if template is None:
        template = default if default is not None else key
    try:
        return str(template).format(**values)
    except (KeyError, IndexError, ValueError):
        return str(template)


def store_plugin_text(namespace, key, language, value, max_bytes=48 * 1024):
    """Store a translation in the current numbered chunk, creating the next chunk when full."""
    language = normalize_language(language)
    folder = "farsi" if language == "fa" else "english"
    prefix = folder
    directory = LOCALES_DIR.parent / "locals" / folder
    directory.mkdir(parents=True, exist_ok=True)
    files = list(directory.glob(f"{prefix}*.json"))
    files.sort(key=lambda item: int(item.stem.replace(prefix, "") or 0))
    target = None
    catalogs = {}
    for file in files:
        try:
            catalog = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if key in catalog.get(namespace, {}):
            target, catalogs = file, catalog
            break
    if target is None:
        catalogs = {}
        if files:
            candidate = files[-1]
            try:
                current = json.loads(candidate.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                current = {}
            projected = dict(current)
            projected.setdefault(namespace, {})[key] = value
            if len(json.dumps(projected, ensure_ascii=False).encode("utf-8")) <= max_bytes:
                target, catalogs = candidate, current
        if target is None:
            next_number = int(files[-1].stem.replace(prefix, "")) + 1 if files else 1
            target = directory / f"{prefix}{next_number}.json"
            catalogs = {}
    catalogs.setdefault(namespace, {})[key] = value
    payload = json.dumps(catalogs, ensure_ascii=False, indent=2)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(payload + "\\n", encoding="utf-8")
    temporary.replace(target)
    _PLUGIN_CATALOG_CACHE.clear()
    return str(target)
