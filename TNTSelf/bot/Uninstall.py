from TNTSelf import client
from TNTSelf import config

STRINGS = {
    "reload": "**{STR} The Reload Self Was Completed!**",
}

@client.Callback(data="UnInstallSelf", onlysubs=False)
async def uninstallself(event):
    send = await event.reply(client.STRINGS["wait"])
    sinclient = client.clients[event.sender_id]
    try:
        await sinclient.log_out()
    except:
        pass
    del client.clients[event.sender_id]
    SESFILE = open(config.SESDIR, "r").read()
    SESSIONS = json.loads(SESFILE)
    del SESSIONS[event.sender_id]
    open(config.SESDIR, "w").write(str(SESSIONS))
    config.SESSIONS = SESSIONS
    await send.edit(client.getstrings(STRINGS)["reload"])
