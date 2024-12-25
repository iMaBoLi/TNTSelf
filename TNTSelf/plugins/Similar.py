from TNTSelf import client

__INFO__ = {
    "Category": "Setting",
    "Name": "Similar",
    "Info": {
        "Help": "To Setting Send Similar Commands!",
        "Commands": {
            "{CMD}Similar <On-Off>": {
                "Help": "To Turn On-Off Send Similar",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "change": "**{STR} The Send Similar Commands Has Been {}!**",
    "similar": "**{STR} Similar Commands:**\n\n",
}

@client.Command(command="Similar (On|Off)")
async def similarmode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("SIMILAR_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

@client.Command(allowedits=False)
async def sendsimilar(event):
    if not event.text: return
    await event.reply("1")
    simmode = event.client.DB.get_key("SIMILAR_MODE") or "OFF"
    if simmode == "ON" and client.functions.check_Cmd(event.text):
        await event.reply("2")
        search = client.functions.search_Cmd(event.text)
        if search:
            await event.reply("3")
            commands = client.getstrings(STRINGS)["similar"]
            for command in client.HELP[search]["Commands"]:    
                CMD = event.client.DB.get_key("CMD_SIMBEL") or "."
                cname = command.replace("{CMD}", CMD)
                commands += f"%%`{cname}`%%\n"
            await event.reply("4")
            await event.reply(commands)