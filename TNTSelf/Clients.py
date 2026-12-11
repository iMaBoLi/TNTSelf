import asyncio
import os
import time
from traceback import format_exc

from telethon import TelegramClient
from telethon.sessions import StringSession

from TNTSelf import config


class MultiClients:
    def __init__(self, sessions, logger, loop):
        self.sessions = sessions if sessions is not None else {}
        self.clients = {}
        self.logger = logger
        self.loop = loop
        self.bot = None
        self._databases = []
        self._extra_clients = []
        self._command_handlers = {}
        self._event_handlers = {}
        self._runtime_started = False

    async def create_clients(self):
        async def connect_one(name, session_string):
            telegram_client = None
            try:
                account_id = int(str(name).rsplit("-", 1)[-1])
                telegram_client = TelegramClient(
                    StringSession(session_string), config.APIID, config.APIHASH, loop=self.loop
                )
                await telegram_client.connect()
                if not await telegram_client.is_user_authorized():
                    raise RuntimeError("The stored user session is no longer authorized")
                self.clients[account_id] = telegram_client
                self.logger.info("User session connected: %s", account_id)
            except Exception:
                self.logger.error("Could not start user session %s:\n%s", name, format_exc())
                if telegram_client:
                    await telegram_client.disconnect()

        await asyncio.gather(
            *(connect_one(name, session) for name, session in list(self.sessions.items())),
            return_exceptions=True,
        )
        self.logger.info("Connected %s/%s user sessions", len(self.clients), len(self.sessions))
        return self.clients

    async def create_client(self, name, session_string):
        account_id = int(str(name).rsplit("-", 1)[-1])
        existing = self.clients.get(account_id)
        if existing and existing.is_connected():
            return existing
        if existing:
            self.clients.pop(account_id, None)
            old_bot = getattr(existing, "bot", None)
            if old_bot and old_bot in self._extra_clients:
                self._extra_clients.remove(old_bot)
                await old_bot.disconnect()
            await existing.disconnect()
        telegram_client = TelegramClient(
            StringSession(session_string), config.APIID, config.APIHASH, loop=self.loop
        )
        try:
            await telegram_client.connect()
            if not await telegram_client.is_user_authorized():
                raise RuntimeError("The new session is not authorized")
            self.clients[account_id] = telegram_client
            await self._add_custom_vars(telegram_client)
            self._bind_registered_handlers(telegram_client)
            if self._runtime_started:
                asyncio.create_task(telegram_client.run_until_disconnected())
            return telegram_client
        except Exception:
            self.logger.error("Could not create session %s:\n%s", name, format_exc())
            self.clients.pop(account_id, None)
            custom_bot = getattr(telegram_client, "bot", None)
            if custom_bot and custom_bot in self._extra_clients:
                self._extra_clients.remove(custom_bot)
                await custom_bot.disconnect()
            await telegram_client.disconnect()
            return None

    def _bind_registered_handlers(self, telegram_client):
        from telethon import events
        for wrapper, pattern, kwargs, allowedits in self._command_handlers.values():
            telegram_client.add_event_handler(wrapper, events.NewMessage(pattern=pattern, **kwargs))
            if allowedits:
                telegram_client.add_event_handler(wrapper, events.MessageEdited(pattern=pattern, **kwargs))
        for wrapper, event in self._event_handlers.values():
            telegram_client.add_event_handler(wrapper, event)

    def on(self, event):
        def decorator(func):
            async def wrapper(event):
                try:
                    await func(event)
                except Exception:
                    error = format_exc()
                    self.logger.error("Unhandled event handler error:\n%s", error)
                    try:
                        await self.bot.send_message(
                            config.LOG_GROUP_ID or config.REALM,
                            f"TNTSelf event error | user={getattr(event, 'sender_id', 'unknown')}\n{error[-3000:]}",
                            parse_mode=None,
                        )
                    except Exception:
                        self.logger.exception("Could not forward event error")
            key = (func.__module__, func.__qualname__)
            self._event_handlers[key] = (wrapper, event)
            for telegram_client in self.clients.values():
                telegram_client.add_event_handler(wrapper, event)
            return wrapper
        return decorator

    async def _run_all_clients(self):
        self._runtime_started = True
        active = [item for item in [self.bot, *self.clients.values()] if item]
        await asyncio.gather(*(item.run_until_disconnected() for item in active))

    def run_all_clients(self, loop=None):
        return (loop or self.loop).run_until_complete(self._run_all_clients())

    async def run_client(self, telegram_client):
        await telegram_client.run_until_disconnected()

    async def add_client_vars(self, telegram_client):
        await self._add_custom_vars(telegram_client)

    async def add_custom_vars(self):
        # Global helpers/database are initialized exactly once by __main__.
        for telegram_client in list(self.clients.values()):
            if telegram_client.is_connected() and not hasattr(telegram_client, "DB"):
                await self._add_custom_vars(telegram_client)

    async def _add_custom_vars(self, telegram_client):
        from TNTSelf.functions import DATABASE
        from TNTSelf.functions.fasttelethon import fast_updown

        info = await telegram_client.get_me()
        telegram_client.me = info
        telegram_client.id = info.id
        db = DATABASE(info.id)
        self._databases.append(db)
        telegram_client.DB = db

        account_path = os.path.join(config.MAINPATH, str(info.id))
        os.makedirs(os.path.join(account_path, "youtube"), exist_ok=True)
        telegram_client.PATH = account_path + os.sep

        custom_bot, _ = await self.create_bot(telegram_client)
        telegram_client.bot = custom_bot
        telegram_client.REALM = db.get_key("REALM_CHAT") or info.id
        telegram_client.BACKUP = db.get_key("BACKUP_CH") or info.id
        telegram_client.SELF = db.get_key(info.id)
        telegram_client.START_TIME = time.time()
        telegram_client.fast = fast_updown(telegram_client)
        self.logger.info("Runtime variables initialized for %s", info.id)

    async def create_bot(self, telegram_client, token=None):
        custom_bot = None
        try:
            bot_session = None
            if token:
                custom_bot = TelegramClient(StringSession(), config.APIID, config.APIHASH, loop=self.loop)
                await custom_bot.start(bot_token=token)
            else:
                bot_session = telegram_client.DB.get_key("BOTSESSION")
                if not bot_session:
                    return None, None
                custom_bot = TelegramClient(
                    StringSession(bot_session), config.APIID, config.APIHASH, loop=self.loop
                )
                await custom_bot.connect()
                if not await custom_bot.is_user_authorized():
                    raise RuntimeError("Custom bot session is not authorized")
            self._extra_clients.append(custom_bot)
            return custom_bot, custom_bot.session.save()
        except Exception:
            self.logger.error("Could not start custom bot for %s:\n%s", getattr(telegram_client, "id", "?"), format_exc())
            if custom_bot:
                await custom_bot.disconnect()
            return None, None

    async def close(self):
        clients = [*self.clients.values(), *self._extra_clients]
        if self.bot:
            clients.append(self.bot)
        await asyncio.gather(
            *(item.disconnect() for item in clients if item and item.is_connected()),
            return_exceptions=True,
        )
        databases = list(self._databases)
        global_database = getattr(self, "DB", None)
        if global_database and global_database not in databases:
            databases.append(global_database)
        for database in databases:
            try:
                database.close()
            except Exception:
                self.logger.exception("Database close failed")
