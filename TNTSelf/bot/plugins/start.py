from TNTSelf.bot import BOT

@BOT.on(events.NewMessage(pattern="/start"))
async def startmes(event):
    await event.reply('Hey!')
