from TNTSelf import client

STRINGS = {
    "start": "**{STR} Hello {}**\n\n**{STR} Welcome To TNT Self Manager Bot!**",
}

@client.BotCommand(pattern="/start")
async def startcmd(event):
    mention = client.functions.mention(event.sender)
    text = client.getstrings(STRINGS)["start"].format(memtion)
    await event.reply(text)
