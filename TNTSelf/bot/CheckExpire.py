from TNTSelf import client
from .Uninstall import uninstall_self
from .Menus import convert_expire
from expiringdict import ExpiringDict
import aiocron
import datetime

STRINGS = {
    "ended": "**{STR} Your Expire Is Ended!**\n\n**⚠️ Self Has Been Removed From Server!**",
    "ending": "**{STR} Your Expire Is Ending! ♻️**\n\n**• Expire:** ( `{}` )",
    "revoke": "**{STR} Your Session Has Been Revoked!**\n\n**⚠️ Self Has Been Removed From Server!**",
}

# Define an expiring dictionary for clients with a TTL of 1 minute
client_expiry = ExpiringDict(max_len=1000, max_age_seconds=60)

@aiocron.crontab("*/1 * * * *")
async def checkexpires():
    allclients = client.clients
    for userid in allclients:
        data = client.DB.get_key(userid)
        if data["Expires"] < 0:
            data["Expires"] = 0
            client.DB.set_key(userid, data)
        if data["Expires"] > 0 and data["Runned"]:
            # Check if the user is already in the expiring dictionary
            if userid in client_expiry:
                continue
            # Add user to the expiring dictionary
            client_expiry[userid] = datetime.datetime.now()
            data["Expires"] -= 1
            client.DB.set_key(userid, data)
            expires = data["Expires"]
            if expires == 0:
                await uninstall_self(userid)
                text = client.getstrings(STRINGS)["ended"]
                await client.bot.send_message(userid, text)
            elif expires in [5, 60, 1440, 2880, 4320, 7200]:
                text = client.getstrings(STRINGS)["ending"].format(convert_expire(expires))
                await client.bot.send_message(userid, text)
        if data["Expires"] == 0:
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