from TNTSelf import client
from rubpy import filters

for sinclient in client.clients:
    sinclient = client.clients[sinclient]
    if not sinclient.RUBIKA:
        continue
    @sinclient.RUBIKA.on_message_updates(filters.commands(['ping', 'Ping']))
    async def ping(update):
        await update.reply("**• Pong !!**")