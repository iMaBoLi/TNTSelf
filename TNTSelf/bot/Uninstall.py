from TNTSelf import client
from TNTSelf import config
import json

STRINGS = {
    "uninstall": "**{STR} The UnInstall Self Was Completed!**",
}

@client.Callback(data="UninstallSelf", onlysubs=False)
async def uninstallself(event):
    send = await event.reply(client.STRINGS["wait"])
    sinclient = client.clients[event.sender_id]
    try:
        #await sinclient.log_out()
        client
    except:
        pass
    del client.clients[event.sender_id]
    SESFILE = open(config.SESDIR, "r").read()
    SESSIONS = json.loads(SESFILE)
    SESNAME = f"User-{event.sender_id}"
    del SESSIONS[SESNAME]
    NEWSESSION = json.dumps(SESSIONS, indent=4)
    open(config.SESDIR, "w").write(str(SESSIONS))
    config.SESSIONS = SESSIONS
    data = client.DB.get_key(event.sender_id)
    data["Runned"] = False
    client.DB.set_key(event.sender_id, data)
    await send.edit(client.getstrings(STRINGS)["uninstall"])
