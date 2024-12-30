from telethon import TelegramClient
from telethon.sessions import StringSession
from traceback import format_exc
import asyncio
import logging
import os

class MultiClients:
    def __init__(self, sessions, logger):
        self.sessions = sessions
        self.clients = {}
        self.logger = logger
        self.create_clients()

    def create_clients(self):
        for session in self.sessions:
            api_id = int(self.sessions[session]["api_id"])
            api_hash = self.sessions[session]["api_hash"]
            user_id = self.sessions[session]["user_id"]
            sessionstring = self.sessions[session]["session"]
            botsession = self.sessions[session]["botsession"]
            self.logger.info(f"• Setup Self ( {session} ) ...")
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
                self.clients.update({user_id: _client})
            except:
                self.logger.error(f"• Error In Setup Self ( {session} ) :")
                self.logger.error(format_exc())
            self.logger.info(f"• Setup Self ( {session} ) Completed!")
        self.logger.info(f"• Setup ( {len(self.clients)} ) Self Completed!")

    def on(self, event):
        def decorator(func):
            async def wrapper(event):
                try:
                    await func(event)
                except:
                    errortext = f"**• Error :**\n\n`{format_exc()}`"
                    await event.client.bot.send_message(event.client.REALM, errortext)
            for cli in self.clients:
                self.clients[cli].add_event_handler(wrapper, event)
            return wrapper
        return decorator

    def run_all_clients(self):
        loop = asyncio.get_event_loop()
        loop.run_until_complete(self._run_all_clients())

    async def _run_all_clients(self):
        tasks = list()
        for client in self.clients:
            cli = self.clients[client]
            await cli.start()
            tasks.append(cli.run_until_disconnected())
            await cli.bot.start()
            tasks.append(cli.bot.run_until_disconnected())
        done, tasks = await asyncio.gather(*tasks)

    def add_coustom_vars(self):
        from TNTSelf.functions import add_vars
        add_vars()
        for client in self.clients:
            client = self.clients[client]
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

        CMD = DB.get_key("CMD") or "."
        setattr(client, "CMD", CMD)
        setattr(client.bot, "CMD", CMD)
        STR = DB.get_key("STR") or "."
        setattr(client, "STR", STR)
        setattr(client.bot, "STR", STR)
        setattr(client, "COMMANDS", [])

        from TNTSelf.functions.fasttelethon import fast_updown
        setattr(client, "fast", fast_updown(client))

        MAINPATH = "downloads/"
        PATH = MAINPATH + str(info.id) + "/"
        if not os.path.exists(PATH):
            os.mkdir(PATH)
        setattr(client, "PATH", PATH)
        setattr(client.bot, "PATH", PATH)
        self.logger.info(f"• Self Vars For ( {info.id} ) Successfuly Added!")