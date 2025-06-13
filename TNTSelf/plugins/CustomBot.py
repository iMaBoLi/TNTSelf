from TNTSelf import client
import os

STRINGS = {
    "setbot": "**{STR} The Custom Bot Token Has Been Saved!**\n\n**{STR} Bot Username:** ( `{}` )\n**{STR} Bot Name:** ( `{}` )\n\n**{STR} Token:** ( `{}` )",
    "invtoken": "**{STR} The Telegram Bot Token** ( `{}` ) **Is Invalid!**",
 }

@client.Command(command="SetBot (.*)")
async def setcustombot(event):
    await event.edit(client.STRINGS["wait"])
    bottoken = event.pattern_match.group(1)
    mybot, strsession = await client.create_bot(event.client, token=bottoken)
    if not mybot:
        return await event.edit(client.getstrings(STRINGS)["invtoken"].format(bottoken))
    setattr(event.client, "mybot", mybot)
    event.client.DB.set_key("BOTSESSION", strsession)
    info = await event.client.mybot.get_me()
    fullname = f"{info.first_name} {info.last_name}" if info.last_name else info.first_name
    await event.edit(client.getstrings(STRINGS)["setbot"].format(f"@{info.username}", fullname, bottoken))  