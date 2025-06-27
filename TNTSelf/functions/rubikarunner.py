from TNTSelf import client
from pyrubi.types import Message

def rubikarunner(rclient):
    @rclient.on_message(regexp="ping")
    def ping(message: Message):
        message.reply("**• Pong !!**")
    return ping