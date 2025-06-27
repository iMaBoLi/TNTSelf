from TNTSelf import client

@client.RubikaCommand(command="ping")
def ping(update):
    update.reply("**• Pong !!**")