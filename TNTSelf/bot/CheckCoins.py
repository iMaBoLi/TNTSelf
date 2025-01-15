from TNTSelf import client
from .Uninstall import uninstall_self
import aiocron

@aiocron.crontab("*/1 * * * *")
async def checkcoins():
    allclients = client.clients
    for userid in allclients:
        data = client.DB.get_key(userid)
        if data["Coins"] < 0:
            data["Coins"] = 0
            client.DB.set_key(userid, data)
        if data["Coins"] > 0 and data["Runned"]:
            data["Coins"] -= 1
            client.DB.set_key(userid, data)
            coins = data["Coins"]
            if coins == 0:
                await uninstall_self(userid)
                await client.bot.send_message(userid, f"**• Your Coins Is Ended!**\n\n** Your Self Has Been Removed!**")
            elif coins <= 10 and round(coins % 2) == 0:
                await client.bot.send_message(userid, f"**• Your Coins Is Ending!**\n\n**🪙 Coins:** ( `{coins}` )")
        if data["Coins"] == 0:
            await uninstall_self(userid)

@aiocron.crontab("*/1 * * * *")
async def checkself():
    allclients = client.clients
    for userid in allclients:
        sinclient = allclients[userid]
        connect = sinclient.is_connected()
        if not connect:
            await uninstall_self(userid)
            data = client.DB.get_key(userid)
            data["Runned"] = False
            client.DB.set_key(userid, data)
            await client.bot.send_message(userid, f"**• Your Session Has Been Revoked!**\n\n** Self Has Been Removed!**")