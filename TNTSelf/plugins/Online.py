from pyrogram.raw import functions
from TNTSelf import client

__NAME__ = "Online"
__INFO__ = {
    "Help": "To Setting Online Status For Account!",
    "Commands": {
        "{CMD}Online <On-Off>": {
            "Help": "To Turn On-Off Online Mode"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Online Mode Has Been {}!**"
}

@client.Command(command="Online (On|Off)")
async def onlinemode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("ONLINE_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

async def autoonliner():
    for sinclient in list(client.clients.values()):
        if (sinclient.DB.get_key("ONLINE_MODE") or "OFF") != "ON": continue
        try:
            await sinclient.invoke(functions.account.UpdateStatus(offline=False))
        except Exception as error:
            client.LOGS.warning("Online status update failed: %s", error)

client.scheduler.add_job(autoonliner, "interval", seconds=20)
