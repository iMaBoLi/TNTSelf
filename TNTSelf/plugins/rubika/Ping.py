from TNTSelf import client

for sinclient in client.clients:
    sinclient = client.clients[sinclient]
    if not sinclient.RUBIKA:
        continue
    @sinclient.RUBIKA.on_message_updates(filters.commands(['ping', 'ping']))
    async def ping(update):
        await update.reply("**• Pong !!**")
