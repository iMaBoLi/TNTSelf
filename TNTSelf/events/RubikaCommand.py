from TNTSelf import client
from traceback import format_exc
import time
import re

def RubikaCommand(
    command=None,
    onlysudo=True,
    filters=[],
    **kwargs,
):
    CMD = client.CMD
    pattern = f"(?i)^\\{CMD}{command}$"
    def decorator(func):
        async def wrapper(event):
            try:
                await func(event)
            except:
                newerror = str(format_exc())
                client.LOGS.error(newerror)
                errortext = f"**• Error In Rubika Commands!**\n\n`{newerror}`"
                await client.bot.send_message(client.REALM, errortext)
        for sinclient in client.clients:
            sinclient = client.clients[sinclient]
            if sinclient.RUBIKA:
                sinclient.RUBIKA.methods.add_handler(wrapper, regexp=pattern, filters=filters, **kwargs)
        return wrapper
    return decorator