from rubpy import Client
from rubpy.sessions import StringSession

bot = Client(
    name=StringSession(),
)

bot.run()