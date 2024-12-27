from TNTSelf.bot import BOT
from TNTSelf.bot.events import Command
from telethon import events

@Command(pattern="/start"))
async def startmes(event):
    INFO = await BOT.get_entity(event.sender_id)
    mention = BOT.client.functions.mention(INFO)
    await event.reply(f"Hi, {memtion}!")