from TNTSelf.bot import BOT
from TNTSelf import client, MAINCONFIG
from TNTSelf.bot.events import Command
import asyncio
import json

@Command(pattern="/install")
async def newinstall(event):
    BASE = {
        "api_id": "",
        "api_hash": "",
        "session": "",
        "botsession": "",
    }
    async with BOT.conversation(event.chat_id) as conv:
        send = await event.respond(f"**• Please Send Your Install Information:**\n\n**• Ex:**\n`{str(BASE)}`")
        response = await conv.get_response(send.id)
        info = str(response.text)
    session = json.load(info)
    _client = client.create_client(session)
    if not _client:
        return await event.reply("**• Your Entered Install Information Is Invalid!**")
    client.add_coustom_vars(_client)
    client.functions.load_plugins(client.PLUGINS, reload=True)
    loop = asyncio.get_event_loop()
    loop.run_until_complete(client.run_all_clients(clients=_client))
    DATA = open(MAINCONFIG, "r").read()
    SESSIONS = eval(DATA)
    name = str(len(SESSIONS) + 1)
    SESSIONS[name] = session
    sesinfo = json.dumps(SESSIONS, indent=4)
    open(MAINCONFIG, "r").write(str(sesinfo))
    await event.reply("**• Your Self Has Been Installed!**")