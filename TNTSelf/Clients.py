from TNTSelf import config
from telethon import TelegramClient
from telethon.sessions import StringSession
from rubpy import Client as RubClient
from pytgcalls import PyTgCalls
from pytgcalls import idle
from traceback import format_exc
import asyncio
import nest_asyncio
import logging
import os
import json
import shutil
import time

class MultiClients:
    def __init__(self, sessions, logger):
        self.sessions = sessions
        self.clients = {}
        self.logger = logger
        self.create_clients()

    def create_clients(self):
        for session in self.sessions:
            sessionstring = self.sessions[session]
            clname = int(session.split("-")[-1])
            self.logger.info(f"• Setup Self ( {clname} ) ...")
            try:
                _client = TelegramClient(
                    session=StringSession(sessionstring),
                    api_id=int(config.APIID),
                    api_hash=config.APIHASH,
                )
                _client.start(phone="+989120000000")
                rubbot = await self.create_rubika(_client)
                _client.RUBIKA = rubbot
                call_py = PyTgCalls(_client)
                _client.CALLPY = call_py
                try:
                    self.clients.update({clname: _client})
                except:
                    self.logger.error(f"• Error In Setup Self ( {clname} ) :")
                    self.logger.error(format_exc())
                    SESFILE = open(config.SESDIR, "r").read()
                    SESSIONS = eval(SESFILE)
                    SESNAME = f"User-{clname}"
                    if SESNAME in SESSIONS:
                        del SESSIONS[SESNAME]
                        NEWSESSION = json.dumps(SESSIONS, indent=4)
                        open(config.SESDIR, "w").write(str(SESSIONS))
                        config.SESSIONS = SESSIONS
            except:
                self.logger.error(f"• Error In Setup Self ( {clname} ) :")
                self.logger.error(format_exc())
            self.logger.info(f"• Setup Self ( {clname} ) Completed!")
        self.logger.info(f"• Setup ( {len(self.clients)} ) Self Ended!")

    async def create_client(self, name, ssession):
        self.logger.info(f"• Setup Self ( {name} ) ...")
        _client = None
        try:
            _client = TelegramClient(
                session=StringSession(ssession),
                api_id=int(config.APIID),
                api_hash=config.APIHASH,
            )
            await _client.start()
            rubbot = await self.create_rubika(_client)
            _client.RUBIKA = rubbot
            call_py = PyTgCalls(_client)
            _client.CALLPY = call_py
            clname = int(name.split("-")[-1])
            self.clients.update({clname: _client})
        except:
            self.logger.error(f"• Error In Setup Self ( {name} ) :")
            self.logger.error(format_exc())
        self.logger.info(f"• Setup Self ( {name} ) Ended!")
        return _client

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
        await self.bot.start()
        tasks.append(self.bot.run_until_disconnected())
        done, tasks = await asyncio.gather(*tasks)
        for client in self.clients:
            tasks = list()
            cli = self.clients[client]
            await cli.start()
            await cli.CALLPY.start()
            if cli.RUBIKA:
                await cli.RUBIKA.connect()
                try:
                    await cli.RUBIKA.get_me()
                    tasks.append(cli.RUBIKA.run())
                except:
                    pass
            tasks.append(cli.run_until_disconnected())
            try:
                done, tasks = await asyncio.gather(*tasks)
            except:
                tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
                for task in tasks:
                    task.cancel()

    async def run_client(self, client):
        tasks = list()
        await client.start()
        await client.CALLPY.start()
        tasks.append(cli.run_until_disconnected())
        done, tasks = await asyncio.gather(*tasks)

    def add_client_vars(self, client):
        nest_asyncio.apply()
        loop = asyncio.get_event_loop()
        loop.run_until_complete(self._add_coustom_vars(client))

    def add_coustom_vars(self):
        from TNTSelf.functions import add_vars
        add_vars()
        allclients = self.clients
        for userid in allclients:
            client = allclients[userid]
            if client.is_connected():
                loop = asyncio.get_event_loop()
                loop.run_until_complete(self._add_coustom_vars(client))

    async def _add_coustom_vars(self, client):
        
        from TNTSelf.functions import DATABASE
        
        info = await client.get_me()
        setattr(client, "me", info)
        setattr(client, "id", info.id)
        
        DB = DATABASE(info.id)
        setattr(client, "DB", DB)
        
        PATH = self.MAINPATH + str(info.id) + "/"
        if os.path.exists(PATH):
            shutil.rmtree(PATH)
        os.mkdir(PATH)
        setattr(client, "PATH", PATH)

        MYBOT, _ = await self.create_bot(client)
        setattr(client, "bot", MYBOT)
            
        REALM = DB.get_key("REALM_CHAT") or info.id
        setattr(client, "REALM", REALM)
        BACKUP = DB.get_key("BACKUP_CH") or info.id
        setattr(client, "BACKUP", BACKUP)
        
        SELFINFO = self.DB.get_key(info.id)
        client.SELF = SELFINFO
        
        setattr(client, "START_TIME", time.time())

        from TNTSelf.functions.fasttelethon import fast_updown
        setattr(client, "fast", fast_updown(client))
        
        OTHERPATHS = ["youtube/"]
        
        for opath in OTHERPATHS:
            fopath = PATH + opath
            if os.path.exists(fopath):
                shutil.rmtree(fopath) 
            os.mkdir(fopath)
            
        dkeys = ["DOZ_GAMES", "4IROW_GAMES", "CHESS_GAMES", "ADDING_LOGOS"]
        for dkey in dkeys:
            DB.del_key(dkey)

        self.logger.info(f"• Self Vars For ( {info.id} ) Successfuly Added!")
        
    async def create_bot(self, client, token=None):
        try:
            if token:
                MYBOT = TelegramClient(
                    session=StringSession(),
                    api_id=config.APIID,
                    api_hash=config.APIHASH,
                )
                await MYBOT.start(bot_token=token)
                strsession = MYBOT.session.save()
                return MYBOT, strsession
            else:
                botsession = client.DB.get_key("BOTSESSION")
                if botsession:
                    MYBOT = TelegramClient(
                        session=StringSession(botsession),
                        api_id=config.APIID,
                        api_hash=config.APIHASH,
                    )
                    await MYBOT.start()
                    strsession = MYBOT.session.save()
                    return MYBOT, strsession
            return None, None
        except:
            self.logger.error(format_exc())
            return None, None
            
    async def create_rubika(self, client):
        try:
            rubinfo = client.DB.get_key("RUBIKA_SESSION") or {}
            if rubinfo:
                getmsg = await client.get_messages(int(rubinfo["chat_id"]), ids=int(rubinfo["msg_id"]))
                sesfile = await getmsg.download_media(rubinfo["file_name"])
                RUBBOT = RubClient(sesfile)
                return RUBBOT
            return None
        except:
            self.logger.error(format_exc())
            return None