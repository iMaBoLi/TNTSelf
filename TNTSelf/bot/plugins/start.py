from TNTSelf.bot import BOT
from telethon import events

@BOT.on(events.NewMessage(pattern="/start"))
async def startmes(event):
    await event.reply('Hey!')
