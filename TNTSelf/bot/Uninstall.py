from TNTSelf import client
from TNTSelf import config
import json

STRINGS = {
    "uninstall": "**{STR} The UnInstall Self Was Completed ✔️!**",
    "uninstalluser": "**{STR} The UnInstall Self Of User** ( `{}` ) **Was Completed ✔️!**",
}

@client.Callback(data="UninstallSelf", onlysubs=False)
async def uninsself(event):
    await uninstall_self(event.sender_id)
    
@client.Callback(data="UninstallUserSelf\\:(.*)", onlysubs=False)
async def uninsself(event):
    userid = int(event.data_match.group(1).decode('utf-8'))
    send = await event.reply(client.STRINGS["wait"])
    await uninstall_self(userid)
    await send.edit(client.getstrings(STRINGS)["uninstalluser"].format(userid))

async def uninstall_self(userid):
    try:
        send = await client.bot.send_message(userid, client.STRINGS["wait"])
    except:
        pass
    if userid in client.clients:
        sinclient = client.clients[userid]
        await sinclient.log_out()
        del client.clients[userid]
    SESFILE = open(config.SESDIR, "r").read()
    SESSIONS = eval(SESFILE)
    SESNAME = f"User-{userid}"
    if SESNAME in SESSIONS:
        del SESSIONS[SESNAME]
        NEWSESSION = json.dumps(SESSIONS, indent=4)
        open(config.SESDIR, "w").write(str(SESSIONS))
        config.SESSIONS = SESSIONS
    data = client.DB.get_key(userid)
    data["Runned"] = False
    client.DB.set_key(userid, data)
    try:
        await send.edit(client.getstrings(STRINGS)["uninstall"])
    except:
        pass
