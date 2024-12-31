from TNTSelf import client
from telethon import events
from .Reload import reload_plugins

__INFO__ = {
    "Category": "Setting",
    "Name": "Command",
    "Info": {
        "Help": "To Setting Your Command Starter!",
        "Commands": {
            "{CMD}SetCmd <Text>": {
                "Help": "To Set Commamd Starter",
                "Input": {
                    "<Text>": "Command Starter",
                },
            },
            "DelCmd": {
                "Help": "To Delete Commamd Starter",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "setcmd": "**{STR} The Simbel** ( `{}` ) **Is Set For Commands Starter!**",
    "delcmd": "**{STR} The Commands Starter Was Deleted!**",
}

@client.Command(command="SetCmd (.*)")
async def cmdstart(event):
    await event.edit(client.STRINGS["wait"])
    cmd = (event.pattern_match.group(1))[0]
    event.client.DB.set_key("CMD", cmd)
    event.client.CMD = cmd
    await event.edit(client.getstrings(STRINGS)["setcmd"].format(cmd))
    reload_plugins()
    
@client.Command(command="(?i)^\\DelCmd$", custom=True)
async def delcmd(event):
    await event.edit(client.STRINGS["wait"])
    event.client.DB.set_key("CMD", "")
    event.client.CMD = ""
    await event.edit(client.getstrings(STRINGS)["delcmd"])
    reload_plugins()