from TNTSelf import client

__NAME__ = "Realm"
__INFO__ = {
    "Help": "To Setting Your Realm Chat!",
    "Commands": {
        "{CMD}SetRealm": {
            "Help": "To Set Realm",
            "Note": "Send In Groups. In A Topic Group Anti Delete, Auto Voice, Secretary And Alerts Get Their Own Topics"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

__NAME__ = "BackUp"
__INFO__ = {
    "Help": "To Setting Your BackUp Channel!",
    "Commands": {
        "{CMD}SetBackUp": {
            "Help": "To Set BackUp",
            "Note": "Send In Channels"
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "setrealm": "**{STR} This Chat Is Saved For Realm Chat!**",
    "setback": "**{STR} This Channel Is Saved For BackUp Channel!**"
}

@client.Command(command="SetRealm")
async def realm(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_group:
        return await event.edit(client.STRINGS["only"]["Group"])
    event.client.DB.set_key("REALM_CHAT", event.chat_id)
    event.client.REALM = event.chat_id
    await event.edit(client.getstrings(STRINGS)["setrealm"])

@client.Command(command="SetBackUp")
async def backup(event):
    await event.edit(client.STRINGS["wait"])
    if not event.is_ch:
        return await event.edit(client.STRINGS["only"]["Channel"])
    event.client.DB.set_key("BACKUP_CH", event.chat_id)
    event.client.BACKUP = event.chat_id
    await event.edit(client.getstrings(STRINGS)["setback"])