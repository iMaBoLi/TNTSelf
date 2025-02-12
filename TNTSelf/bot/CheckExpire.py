from TNTSelf import client
from .Uninstall import uninstall_self
from async_cron.job import CronJob
import aiocron

STRINGS = {
    "ended": "**{STR} Your Coins🪙 Is Ended!**\n\n**⚠️ Self Has Been Removed From Server!**",
    "ending": "**{STR} Your Coins Is Ending! ♻️**\n\n**🪙 Coins:** ( `{}` )",
    "dedcoin": "**{STR} Oww, One Coin Was Deducted From Your Coins! ♻️**\n\n**🪙 Coins:** ( `{}` )",
    "revoke": "**{STR} Your Session Has Been Revoked!**\n\n**⚠️ Self Has Been Removed From Server!**",
}

async def myjob():
    await client.bot.send_message(client.REALM, "TEST")

myjob = CronJob(name="Test").every(50).second.go(myjob)
client.CronJob.add_job(myjob)

@aiocron.crontab("0 0 * * *")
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
                text = client.getstrings(STRINGS)["ended"]
                await client.bot.send_message(userid, text)
            elif coins <= 10 and round(coins % 2) == 0:
                text = client.getstrings(STRINGS)["ending"].format(coins)
                await client.bot.send_message(userid, text)
            else:
                text = client.getstrings(STRINGS)["dedcoin"].format(coins)
                await client.bot.send_message(userid, text)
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
            text = client.getstrings(STRINGS)["revoke"]
            await client.bot.send_message(userid, text)
        else:
            data = client.DB.get_key(userid)
            if not data["Runned"]:
                data["Runned"] = True
                client.DB.set_key(userid, data)
