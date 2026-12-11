import asyncio
import os
import time
from traceback import format_exc

from telethon import TelegramClient
from telethon.sessions import StringSession

from TNTSelf import config


class MultiClients:
    def __init__(self, sessions, logger, loop):
        self.sessions = sessions or {}
        self.clients = {}
        self.logger = logger
        self.loop = loop
        self.bot = None
        self._databases = []
        self._extra_clients = []

    async def create_clients(self):
        """Connect user sessions concurrently without blocking the event loop."""
        async def connect_one(name, session_string):
            try:
                account_id = int(str(name).rsplit("-", 1)[-1])
                telegram_client = TelegramClient(
                    StringSession(session_string),
                    config.APIID,
                    config.APIHASH,
                    loop=self.loop,
                )
                await telegram_client.start()
                self.clients[account_id] = telegram_client
                self.logger.info("User session connected: %s", account_id)
            except Exception:
                self.logger.error("Could not start user session %s:\n%s", name, format_exc())

        await asyncio.gather(
            *(connect_one(name, session) for name, session in self.sessions.items()),
            return_exceptions=True,
        )
        self.logger.info("Connected %s/%s user sessions", len(self.clients), len(self.sessions))
        return self.clients

    async def create_client(self, name, session_string):
        try:
            account_id = int(str(name).rsplit("-", 1)[-1])
            telegram_client = TelegramClient(
                StringSession(session_string),
                config.APIID,
                config.APIHASH,
                loop=self.loop,
            )
            await telegram_client.start()
            self.clients[account_id] = telegram_client
            await self._add_custom_vars(telegram_client)
            return telegram_client
        except Exception:
            self.logger.error("Could not create session %s:\n%s", name, format_exc())
            return None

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
                            f"TNTSelf event error\nUser: {getattr(event, 'sender_id', 'unknown')}\n{error[-3000:]}",
                            parse_mode=None,
                        )
                    except Exception:
                        self.logger.exception("Could not forward event error to log group")
            for telegram_client in self.clients.values():
                telegram_client.add_event_handler(wrapper, event)
            return wrapper
        return decorator

    async def _run_all_clients(self):
        active = [self.bot, *self.clients.values()]
        await asyncio.gather(
            *(telegram_client.run_until_disconnected() for telegram_client in active)
        )

    def run_all_clients(self, loop=None):
        target_loop = loop or self.loop
        return target_loop.run_until_complete(self._run_all_clients())

    async def run_client(self, telegram_client):
        await telegram_client.run_until_disconnected()

    async def add_client_vars(self, telegram_client):
        await self._add_custom_vars(telegram_client)

    async def add_custom_vars(self):
        from TNTSelf.functions import add_vars
        add_vars()
        for telegram_client in self.clients.values():
            if telegram_client.is_connected():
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
        os.makedirs(account_path, exist_ok=True)
        telegram_client.PATH = account_path + os.sep

        custom_bot, _ = await self.create_bot(telegram_client)
        telegram_client.bot = custom_bot

        telegram_client.REALM = db.get_key("REALM_CHAT") or info.id
        telegram_client.BACKUP = db.get_key("BACKUP_CH") or info.id
        telegram_client.SELF = db.get_key(info.id)
        telegram_client.START_TIME = time.time()
        telegram_client.fast = fast_updown(telegram_client)

        os.makedirs(os.path.join(account_path, "youtube"), exist_ok=True)
        self.logger.info("Runtime variables initialized for %s", info.id)

    async def create_bot(self, telegram_client, token=None):
        try:
            if token:
                custom_bot = TelegramClient(
                    StringSession(), config.APIID, config.APIHASH, loop=self.loop
                )
                await custom_bot.start(bot_token=token)
                self._extra_clients.append(custom_bot)
                return custom_bot, custom_bot.session.save()

            bot_session = telegram_client.DB.get_key("BOTSESSION")
            if not bot_session:
                return None, None

            custom_bot = TelegramClient(
                StringSession(bot_session), config.APIID, config.APIHASH, loop=self.loop
            )
            await custom_bot.start()
            self._extra_clients.append(custom_bot)
            return custom_bot, custom_bot.session.save()
        except Exception:
            self.logger.error("Could not start custom bot for %s:\n%s", telegram_client.id, format_exc())
            return None, None

    async def close(self):
        clients = [*self.clients.values()]
        if self.bot:
            clients.append(self.bot)
        clients.extend(self._extra_clients)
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
