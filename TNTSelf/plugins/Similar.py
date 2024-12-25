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
    if event.chat_id != event.client.REALM: return
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("SIMILAR_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

def search_Cmd(query):
    query = query.split(" ")[0].lower()
    simCMDS = []
    CMD = client.DB.get_key("CMD_SIMBEL") or "."
    for plugin in client.HELP:
        for command in client.HELP[plugin]["Commands"]:
            simcom = command.replace("{CMD}", CMD)
            cname = simcom.split(" ")[0].lower()
            search = re.search(query, cname)
            if search:
                simCMDS.append(simcom)
    return simCMDS

@client.Command(allowedits=False)
async def sendsimilar(event):
    if event.chat_id != event.client.REALM: return
    if not event.text: return
    simmode = event.client.DB.get_key("SIMILAR_MODE") or "OFF"
    if simmode == "ON" and client.functions.check_Cmd(event.text):
        simCMDS = search_Cmd(event.raw_text)
        if simCMDS:
            commands = client.getstrings(STRINGS)["similar"]
            for command in simCMDS:    
                commands += f"%%`{command}`%%\n"
            await event.reply(commands)