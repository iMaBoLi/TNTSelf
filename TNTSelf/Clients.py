from telethon import TelegramClient
from telethon.sessions import StringSession
from traceback import format_exc
import asyncio
import logging
import os

class MultiClients:
    def __init__(self, sessions, logger):
        self.sessions = sessions
        self.clients = list()
        self.logger = logger
        for session in self.sessions:
            self.create_client(self.sessions[session])
        self.logger.info(f"• Setup ( {len(self.clients)} ) Self Completed!")

    def create_client(self, session):
        api_id = session["api_id"]
        api_hash = session["api_hash"]
        sessionstring = session["session"]
        botsession = session["botsession"]
        self.logger.info(f"• Setup Self ( {api_id} ) ...")
        try:
            _client = TelegramClient(
                session=StringSession(sessionstring),
                api_id=int(api_id),
                api_hash=api_hash,
            ).start()
            _client.bot = TelegramClient(
                session=StringSession(botsession),
                api_id=int(api_id),
                api_hash=api_hash,
            ).start()
            self.clients.append(_client)
        except:
            self.logger.error(f"• Error In Setup Self ( {api_id} ) :")
            self.logger.error(format_exc())
            return False
        self.logger.info(f"• Setup Self ( {api_id} ) Completed!")
        return True
        
    def on(self, event):
        def decorator(func):
            async def wrapper(event):
                try:
                    await func(event)
                except:
                    errortext = f"**• Error :**\n\n`{format_exc()}`"
                    await event.client.bot.send_message(event.client.REALM, errortext)
            for cli in self.clients:
                cli.add_event_handler(wrapper, event)
            return wrapper
        return decorator

    def run_all_clients(self,  clients=None):
        clients = clients if clients else self.clients
        loop = asyncio.get_event_loop()
        for sinclient in client.clients:
            sinclient.loop.run_until_complete(self.send_setup(client, sinclient))
        loop.run_until_complete(self._run_all_clients(clients))

    async def send_setup(self, client, sinclient):
        message = client.STRINGS["setup"].format(client.functions.mention(sinclient.me), client.functions.mention(sinclient.bot.me), client.__version__)
        try:
            await sinclient.bot.send_message(sinclient.REALM, message)
        except:
            try:
                await sinclient.bot.send_message(sinclient.me.id, message)
            except:
                pass

    async def _run_all_clients(self, clients):
        tasks = list()
        for cli in clients:
            await cli.start()
            tasks.append(cli.run_until_disconnected())
            await cli.bot.start()
            tasks.append(cli.bot.run_until_disconnected())
        done, tasks = await asyncio.gather(*tasks)

    def add_coustom_vars(self):
        from TNTSelf.functions import add_vars
        add_vars()
        for client in self.clients:
            loop = asyncio.get_event_loop()
            loop.run_until_complete(self._add_coustom_vars(client))

    def add_coustom_var(self, client):
        loop = asyncio.get_event_loop()
        loop.run_until_complete(self._add_coustom_vars(client))

    async def _add_coustom_vars(self, client):
        setattr(client.bot, "user", client)
        from TNTSelf.functions import DATABASE
        info = await client.get_me()
        botinfo = await client.bot.get_me()
        setattr(client, "me", info)
        setattr(client, "id", info.id)
        setattr(client.bot, "me", botinfo)
        setattr(client.bot, "id", botinfo.id)
        setattr(client.bot.user, "me", info)
        DB = DATABASE(info.id)
        setattr(client, "DB", DB)
        setattr(client.bot, "DB", DB)
        REALM = DB.get_key("REALM_CHAT") or info.id
        setattr(client, "REALM", REALM)
        setattr(client.bot, "REALM", REALM)
        BACKUP = DB.get_key("BACKUP_CH") or info.id
        setattr(client, "BACKUP", BACKUP)
        setattr(client.bot, "BACKUP", BACKUP)

        from TNTSelf.functions.fasttelethon import fast_updown
        setattr(client, "fast", fast_updown(client))

        MAINPATH = "downloads/"
        PATH = MAINPATH + str(info.id) + "/"
        if not os.path.exists(PATH):
            os.mkdir(PATH)
        setattr(client, "PATH", PATH)
        setattr(client.bot, "PATH", PATH)
        self.logger.info(f"• Self Vars For ( {info.id} ) Successfuly Added!")