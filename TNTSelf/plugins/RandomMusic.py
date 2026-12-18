from TNTSelf import client
from pyrogram import raw
import random

__NAME__ = "Random Music"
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
            try:
                musics = await sinclient.invoke(raw.functions.users.GetSavedMusic(
                    id=raw.types.InputUserSelf(), offset=0, limit=100, hash=0))
                documents = getattr(musics, "documents", None)
                if not documents:
                    continue
                rmusic = random.choice(documents)
                doc = raw.types.InputDocument(id=rmusic.id, access_hash=rmusic.access_hash,
                                              file_reference=rmusic.file_reference)
                await sinclient.invoke(raw.functions.account.SaveMusic(id=doc, unsave=True))
                await sinclient.invoke(raw.functions.account.SaveMusic(id=doc))
            except Exception:
                client.LOGS.warning("Random profile music failed", exc_info=True)
            
client.scheduler.add_job(autormusic, "cron", minute="*/5")