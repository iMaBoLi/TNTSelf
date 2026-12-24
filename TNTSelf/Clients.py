import asyncio
import os
import time
from traceback import format_exc

from pyrogram import Client, enums, raw

from TNTSelf import config
from TNTSelf.sessions import to_pyrogram

USER_WORKERS = 16


class NotAuthorized(RuntimeError):
    """The stored session is not (or no longer) authorized."""


def build_client(name, session_string=None, bot_token=None, workers=USER_WORKERS):
    """Create a Kurigram client. Never interactive: sessions come from strings/tokens."""
    kwargs = dict(
        api_id=config.APIID,
        api_hash=config.APIHASH,
        in_memory=True,
        parse_mode=enums.ParseMode.MARKDOWN,
        workers=workers,
        skip_updates=True,
        sleep_threshold=config.FLOOD_SLEEP_THRESHOLD,
    )
    if bot_token:
        kwargs["bot_token"] = bot_token
    else:
        kwargs["session_string"] = to_pyrogram(session_string, config.APIID, is_bot=False)
    return Client(name, **kwargs)


async def boot(telegram_client, bot=False):
    """Connect and initialise an already-built client without any prompt."""
    await telegram_client.connect()
    try:
        user_id = await telegram_client.storage.user_id()
        if not user_id:
            # Converted Telethon sessions carry no user id; ask Telegram who we are.
            users = await telegram_client.invoke(
                raw.functions.users.GetUsers(id=[raw.types.InputUserSelf()])
            )
            if not users or getattr(users[0], "id", None) is None or isinstance(users[0], raw.types.UserEmpty):
                raise NotAuthorized("The Stored Session Is Not Authorized")
            await telegram_client.storage.user_id(users[0].id)
            await telegram_client.storage.is_bot(bool(getattr(users[0], "bot", False)))
        await telegram_client.initialize()
    except NotAuthorized:
        await shutdown(telegram_client)
        raise
    except Exception as exc:
        await shutdown(telegram_client)
        raise NotAuthorized(f"{type(exc).__name__}: {exc}") from exc
    return telegram_client


async def shutdown(telegram_client):
    if telegram_client is None:
        return
    try:
        await telegram_client.stop(clear_handlers=False)
        return
    except ConnectionError:
        pass
    except Exception:
        pass
    try:
        if telegram_client.is_connected:
            await telegram_client.disconnect()
    except Exception:
        pass


class MultiClients:
    def __init__(self, sessions, logger, loop):
        self.sessions = sessions if sessions is not None else {}
        self.clients = {}
        self.logger = logger
        self.loop = loop
        self.bot = None
        self._databases = []
        self._extra_clients = []
        self._user_handlers = []      # (handler, group) registered on every user client
        self._bot_handlers = []       # (handler, group) registered on the manager bot

    # ------------------------------------------------------------ handlers
    def _next_group(self):
        # Pyrogram runs only the first matching handler per group; Telethon ran all.
        # A group per handler keeps the old behaviour.
        self._group_counter = getattr(self, "_group_counter", 0) + 1
        return self._group_counter

    def add_user_handler(self, handler, group=None):
        group = self._next_group() if group is None else group
        self._user_handlers.append((handler, group))
        for telegram_client in self.clients.values():
            telegram_client.add_handler(handler, group)

    def add_bot_handler(self, handler, group=None):
        group = self._next_group() if group is None else group
        self._bot_handlers.append((handler, group))
        self.bot.add_handler(handler, group)

    def clear_handlers(self):
        for handler, group in self._user_handlers:
            for telegram_client in self.clients.values():
                try:
                    telegram_client.remove_handler(handler, group)
                except Exception:
                    pass
        for handler, group in self._bot_handlers:
            try:
                self.bot.remove_handler(handler, group)
            except Exception:
                pass
        self._user_handlers.clear()
        self._bot_handlers.clear()

    def _bind_registered_handlers(self, telegram_client):
        for handler, group in self._user_handlers:
            telegram_client.add_handler(handler, group)

    # ------------------------------------------------------------- clients
    async def create_clients(self):
        async def connect_one(name, session_string):
            telegram_client = None
            try:
                account_id = int(str(name).rsplit("-", 1)[-1])
                telegram_client = build_client(f"user{account_id}", session_string)
                await boot(telegram_client)
                self.clients[account_id] = telegram_client
                self.logger.info("User session connected: %s", account_id)
            except Exception:
                self.logger.error("Could Not Start User Session %s:\n%s", name, format_exc())
                await shutdown(telegram_client)

        await asyncio.gather(
            *(connect_one(name, session) for name, session in list(self.sessions.items())),
            return_exceptions=True,
        )
        self.logger.info("Connected %s/%s user sessions", len(self.clients), len(self.sessions))
        return self.clients

    async def create_client(self, name, session_string):
        account_id = int(str(name).rsplit("-", 1)[-1])
        existing = self.clients.get(account_id)
        if existing and existing.is_connected:
            return existing
        if existing:
            self.clients.pop(account_id, None)
            old_bot = getattr(existing, "bot", None)
            if old_bot and old_bot in self._extra_clients:
                self._extra_clients.remove(old_bot)
                await shutdown(old_bot)
            await shutdown(existing)
        telegram_client = build_client(f"user{account_id}", session_string)
        try:
            await boot(telegram_client)
            self.clients[account_id] = telegram_client
            await self._add_custom_vars(telegram_client)
            self._bind_registered_handlers(telegram_client)
            return telegram_client
        except Exception:
            self.logger.error("Could Not Create Session %s:\n%s", name, format_exc())
            self.clients.pop(account_id, None)
            custom_bot = getattr(telegram_client, "bot", None)
            if custom_bot and custom_bot in self._extra_clients:
                self._extra_clients.remove(custom_bot)
                await shutdown(custom_bot)
            await shutdown(telegram_client)
            return None

    async def add_client_vars(self, telegram_client):
        await self._add_custom_vars(telegram_client)

    async def add_custom_vars(self):
        # Global helpers/database are initialized exactly once by __main__.
        for telegram_client in list(self.clients.values()):
            if telegram_client.is_connected and not hasattr(telegram_client, "DB"):
                await self._add_custom_vars(telegram_client)
                self._bind_registered_handlers(telegram_client)

    async def _add_custom_vars(self, telegram_client):
        from TNTSelf.functions import DATABASE

        info = await telegram_client.get_me()
        telegram_client.me = info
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
        self.logger.info("Runtime variables initialized for %s", info.id)

    async def create_bot(self, telegram_client, token=None):
        custom_bot = None
        try:
            if token:
                custom_bot = build_client(f"bot{telegram_client.me.id}", bot_token=token, workers=8)
                await custom_bot.start()
                session = await custom_bot.export_session_string()
            else:
                session = telegram_client.DB.get_key("BOTSESSION")
                if not session:
                    return None, None
                custom_bot = Client(
                    f"bot{telegram_client.me.id}", api_id=config.APIID, api_hash=config.APIHASH,
                    in_memory=True, parse_mode=enums.ParseMode.MARKDOWN, workers=8, skip_updates=True,
                    sleep_threshold=config.FLOOD_SLEEP_THRESHOLD,
                    session_string=to_pyrogram(session, config.APIID, is_bot=True),
                )
                await boot(custom_bot, bot=True)
            self._extra_clients.append(custom_bot)
            return custom_bot, session
        except Exception:
            self.logger.error("Could Not Start Custom Bot For %s:\n%s", getattr(getattr(telegram_client, "me", None), "id", "?"), format_exc())
            await shutdown(custom_bot)
            return None, None

    async def close(self, timeout=10):
        clients = [*self.clients.values(), *self._extra_clients]
        if self.bot:
            clients.append(self.bot)
        # Client.stop() waits for running handlers, so a busy one must not block the exit.
        if clients:
            await asyncio.wait([asyncio.ensure_future(shutdown(item)) for item in clients], timeout=timeout)
        databases = list(self._databases)
        global_database = getattr(self, "DB", None)
        if global_database and global_database not in databases:
            databases.append(global_database)
        for database in databases:
            try:
                database.close()
            except Exception:
                self.logger.exception("Database close failed")
