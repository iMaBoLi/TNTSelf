from TNTSelf import client
from rubpy import filters

for sinclient in client.clients:
    sinclient = client.clients[sinclient]
    if not sinclient.RUBIKA:
        continue
    @sinclient.RUBIKA.on_message(regexp="ping")
    def ping(update):
        update.reply("**• Pong !!**")