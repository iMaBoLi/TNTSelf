from TNTSelf import client
from telethon import functions
import random

__NAME__ = "Random Profile"
__INFO__ = {
    "Help": "To Setting Random Profile Music On Your Profile!",
    "Commands": {
        "{CMD}RMusic <On-Off>": {
            "Help": "To Turn On-Off Random Mode"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Random Profile Music Mode Has Been {}!**"
}

@client.Command(command="RMusic (On|Off)")
async def rmusicmode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("RMUSIC_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

async def autormusic():
    for sinclient in client.clients:
        sinclient = client.clients[sinclient]
        rmusicmode = sinclient.DB.get_key("RMUSIC_MODE") or "OFF"
        if rmusicmode == "ON":
            musics = await event.client(functions.users.GetSavedMusicRequest(id=sinclient.me.id, offset=0, limit=100, hash=range(0, 999999999)))
            rmusic = random.choice(musics.documents)
            await event.client(functions.account.SaveMusicRequest(id=types.InputDocument(id=rmusic.id, access_hash=rmusic.access_hash, file_reference=rmusic.file_reference), unsave=True))
            await event.client(functions.account.SaveMusicRequest(id=types.InputDocument(id=rmusic.id, access_hash=rmusic.access_hash, file_reference=rmusic.file_reference)))
            
client.scheduler.add_job(autormusic, "cron", minute="*/5")