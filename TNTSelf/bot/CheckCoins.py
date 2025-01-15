from TNTSelf import client
from .Uninstall import uninstall_self
import aiocron

@aiocron.crontab("*/1 * * * *")
async def checkcoins():
    for sinclient in client.clients:
        sinclient = client.clients[sinclient]
        data = client.DB.get_key(sinclient)
        if data["Coins"] < 0:
            data["Coins"] = 0
            client.DB.set_key(sinclient, data)
        if data["Coins"] > 0:
            data["Coins"] -= 1
            client.DB.set_key(sinclient, data)
            coins = data["Coins"]
            if coins == 0:
                await uninstall_self(sinclient)
                await client.bot.send_message(sinclient, f"**• Your Coins Is Ended!**\n\n** Your Self Has Been Removed!**")
            elif coins > 10 and round(coins % 3) == 0:
                await client.bot.send_message(sinclient, f"**• Your Coins Is Ending!**\n\n**🪙 Coins:** ( `{coins}` )")