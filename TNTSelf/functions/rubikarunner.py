from TNTSelf import client

def rubikarunner(rclient):
    def ping(update):
        update.reply("**• Pong !!**")
    return rclient.methods.add_handler(ping, regexp="ping", filters=None)