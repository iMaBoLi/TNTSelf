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
            sessionstring = self.sessions[session]["session"]
            self.logger.info(f"• Setup Self ( {session} ) ...")
            try:
                _client = TelegramClient(
                    session=StringSession(sessionstring),
                    api_id=int(api_id),
                    api_hash=api_hash,
                ).start()
                clname = int(session.split("-")[-1])
                self.clients.update({session: _client})
            except:
                self.logger.error(f"• Error In Setup Self ( {session} ) :")
                self.logger.error(format_exc())
            self.logger.info(f"• Setup Self ( {session} ) Completed!")
        self.logger.info(f"• Setup ( {len(self.clients)} ) Self Completed!")

    def create_client(self, name, session):
        api_id = int(session["api_id"])
        api_hash = session["api_hash"]
        sessionstring = session["session"]
        self.logger.info(f"• Setup Self ( {name} ) ...")
        try:
            _client = TelegramClient(
                session=StringSession(sessionstring),
                api_id=int(api_id),
                api_hash=api_hash,
            ).start()
            clname = int(session.split("-")[-1])
            self.clients.update({name: _client})
        except:
            self.logger.error(f"• Error In Setup Self ( {name} ) :")
            self.logger.error(format_exc())
        self.logger.info(f"• Setup Self ( {name} ) Completed!")

    def on(self, event):
        def decorator(func):
            async def wrapper(event):
                try:
                    await func(event)
                except:
                    newerror = str(format_exc())
                    self.logger.error(newerror)
                    if hasattr(event, "sender_id"): 
                        errortext = f"**• Error In On Commands!**\n\n**• UserID:** ( `{event.sender_id}` )\n\n`{newerror}`"
                    else:
                        errortext = f"**• Error In On Commands!**\n\n`{newerror}`"
                    await self.bot.send_message(self.REALM, errortext)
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
        done, tasks = await asyncio.gather(*tasks)

    def add_coustom_vars(self):
        from TNTSelf.functions import add_vars
        add_vars()
        for client in self.clients:
            client = self.clients[client]
            loop = asyncio.get_event_loop()
            loop.run_until_complete(self._add_coustom_vars(client))

    async def _add_coustom_vars(self, client):
        from TNTSelf.functions import DATABASE
        info = await client.get_me()
        setattr(client, "me", info)
        setattr(client, "id", info.id)
        DB = DATABASE(info.id)
        setattr(client, "DB", DB)
        REALM = DB.get_key("REALM_CHAT") or info.id
        setattr(client, "REALM", REALM)
        BACKUP = DB.get_key("BACKUP_CH") or info.id
        setattr(client, "BACKUP", BACKUP)
        
        SELFINFO = self.DB.get_key(info.id)
        client.SELF = SELFINFO

        setattr(client, "CMD", ".")

        setattr(client, "COMMANDS", {})

        from TNTSelf.functions.fasttelethon import fast_updown
        setattr(client, "fast", fast_updown(client))

        PATH = self.MAINPATH + str(info.id) + "/"
        if not os.path.exists(PATH):
            os.mkdir(PATH)
        setattr(client, "PATH", PATH)
        self.logger.info(f"• Self Vars For ( {info.id} ) Successfuly Added!")