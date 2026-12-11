from TNTSelf import config
from telethon import TelegramClient
from telethon.sessions import StringSession
from traceback import format_exc
import asyncio
import nest_asyncio
import os
import time


class MultiClients:
    def __init__(self, sessions, logger, loop):
        self.sessions = sessions
        self.clients = {}
        self.logger = logger
        self.loop = loop
        self.create_clients()

    def create_clients(self):
        for session_name, session_string in self.sessions.items():
            try:
                clname = int(session_name.split("-")[-1])
                self.logger.info(f"• Setup Self ( {clname} ) ...")
                telegram_client = TelegramClient(
                    session=StringSession(session_string),
                    api_id=config.APIID,
                    api_hash=config.APIHASH,
                    loop=self.loop,
                )
                telegram_client.start()
                self.clients[clname] = telegram_client
                self.logger.info(f"• Setup Self ( {clname} ) Completed!")
            except Exception:
                self.logger.error(f"• Error In Setup Self ( {session_name} ):")
                self.logger.error(format_exc())
        self.logger.info(f"• Setup ( {len(self.clients)} ) Self Ended!")

    async def create_client(self, name, session_string):
        self.logger.info(f"• Setup Self ( {name} ) ...")
        telegram_client = None
        try:
            telegram_client = TelegramClient(
                session=StringSession(session_string),
                api_id=config.APIID,
                api_hash=config.APIHASH,
                loop=self.loop,
            )
            await telegram_client.start()
            clname = int(name.split("-")[-1])
            self.clients[clname] = telegram_client
        except Exception:
            self.logger.error(f"• Error In Setup Self ( {name} ):")
            self.logger.error(format_exc())
        self.logger.info(f"• Setup Self ( {name} ) Ended!")
        return telegram_client

    def on(self, event):
        def decorator(func):
            async def wrapper(event):
                try:
                    await func(event)
                except Exception:
                    newerror = format_exc()
                    self.logger.error(newerror)
                    if hasattr(event, "sender_id"):
                        errortext = f"**• Error In On Commands!**\n\n**• UserID:** ( `{event.sender_id}` )\n\n`{newerror}`"
                    else:
                        errortext = f"**• Error In On Commands!**\n\n`{newerror}`"
                    await self.bot.send_message(self.REALM, errortext)
            for cli in self.clients.values():
                cli.add_event_handler(wrapper, event)
            return wrapper
        return decorator

    def run_all_clients(self, loop):
        loop.run_until_complete(self._run_all_clients())

    async def _run_all_clients(self):
        await self.bot.start()
        clients = list(self.clients.values())
        if clients:
            await asyncio.gather(*(cli.start() for cli in clients))
        tasks = [self.bot.run_until_disconnected()]
        tasks.extend(cli.run_until_disconnected() for cli in clients)
        await asyncio.gather(*tasks)

    async def run_client(self, client):
        await client.start()
        await client.run_until_disconnected()

    def add_client_vars(self, client):
        nest_asyncio.apply()
        asyncio.get_event_loop().run_until_complete(self._add_custom_vars(client))

    def add_custom_vars(self, loop):
        from TNTSelf.functions import add_vars
        add_vars()
        for telegram_client in self.clients.values():
            if telegram_client.is_connected():
                loop.run_until_complete(self._add_custom_vars(telegram_client))

    async def _add_custom_vars(self, client):
        from TNTSelf.functions import DATABASE

        info = await client.get_me()
        client.me = info
        client.id = info.id

        db = DATABASE(info.id)
        client.DB = db

        path = os.path.join(config.MAINPATH, str(info.id))
        os.makedirs(path, exist_ok=True)
        client.PATH = path + os.sep

        mybot, _ = await self.create_bot(client)
        client.bot = mybot

        client.REALM = db.get_key("REALM_CHAT") or info.id
        client.BACKUP = db.get_key("BACKUP_CH") or info.id
        client.SELF = db.get_key(info.id)
        client.START_TIME = time.time()

        from TNTSelf.functions.fasttelethon import fast_updown
        client.fast = fast_updown(client)

        for subdir in ("youtube",):
            os.makedirs(os.path.join(path, subdir), exist_ok=True)

        self.logger.info(f"• Self Vars For ( {info.id} ) Successfully Added!")

    async def create_bot(self, client, token=None):
        try:
            if token:
                mybot = TelegramClient(
                    session=StringSession(),
                    api_id=config.APIID,
                    api_hash=config.APIHASH,
                    loop=self.loop,
                )
                await mybot.start(bot_token=token)
                return mybot, mybot.session.save()

            bot_session = client.DB.get_key("BOTSESSION")
            if bot_session:
                mybot = TelegramClient(
                    session=StringSession(bot_session),
                    api_id=config.APIID,
                    api_hash=config.APIHASH,
                    loop=self.loop,
                )
                await mybot.start()
                return mybot, mybot.session.save()
            return None, None
        except Exception:
            self.logger.error(format_exc())
            return None, None
