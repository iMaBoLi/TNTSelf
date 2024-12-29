from TNTSelf import client
import re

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

def search_Cmd(event):
    query = event.raw_text
    query = query.split(" ")[0].lower()
    for plugin in client.HELP:
        for command in client.HELP[plugin]["Commands"]:
            simcom = command.replace("{CMD}", event.client.CMD)
            cname = simcom.split(" ")[0].lower()
            if cname == query:
                return plugin, cname
    return None, None

@client.Command(allowedits=False)
async def sendsimilar(event):
    if event.chat_id != event.client.REALM: return
    if not event.text: return
    simmode = event.client.DB.get_key("SIMILAR_MODE") or "OFF"
    if simmode == "ON" and client.functions.check_Cmd(event, event.text):
        plugin, mcom = search_Cmd(event)
        if plugin:
            commands = ""
            for command in client.HELP[plugin]["Commands"]:
                simcom = command.replace("{CMD}", event.client.CMD)
                cname = simcom.split(" ")[0].lower()
                if cname != mcom:
                    commands += f"%%`{simcom}`%%\n"
            if commands:
                commands = client.getstrings(STRINGS)["similar"] + commands
                await event.reply(commands)