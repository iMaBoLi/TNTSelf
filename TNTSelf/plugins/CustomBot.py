from TNTSelf import client
import os

__NAME__ = "Bot"
__INFO__ = {
    "Help": "To Setting Custom Bot For Yourself!",
    "Commands": {
        "{CMD}SetBot <Token>": {
            "Help": "To Set Custom Bot",
            "Input": {
                "<Token>" : "Bot Token"
            },
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "setbot": "**{STR} The Custom Bot Has Been Saved!**\n\n**{STR} Bot Username:** ( `{}` )\n**{STR} Bot Name:** ( `{}` )\n\n**{STR} Token:** ( `{}` )",
    "invtoken": "**{STR} The Telegram Bot Token** ( `{}` ) **Is Invalid!**",
 }

@client.Command(command="SetBot (.*)")
async def setcustombot(event):
    await event.edit(client.STRINGS["wait"])
    bottoken = event.pattern_match.group(1)
    mybot, strsession = await client.create_bot(event.client, token=bottoken)
    if not mybot:
        return await event.edit(client.getstrings(STRINGS)["invtoken"].format(bottoken))
    setattr(event.client, "bot", mybot)
    event.client.DB.set_key("BOTSESSION", strsession)
    info = await event.client.mybot.get_me()
    fullname = f"{info.first_name} {info.last_name}" if info.last_name else info.first_name
    await event.edit(client.getstrings(STRINGS)["setbot"].format(f"@{info.username}", fullname, bottoken))  