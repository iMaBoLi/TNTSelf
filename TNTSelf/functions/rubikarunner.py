from TNTSelf import client

def rubikarunner(rclient):
    @rclient.on_message(regexp="ping")
    def ping(update):
        update.reply("**• Pong !!**")