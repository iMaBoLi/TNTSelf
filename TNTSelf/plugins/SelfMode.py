from TNTSelf import client

__INFO__ = {
    "Category": "Setting",
    "Name": "Self",
    "Info": {
        "Help": "To Active Or Deactive Self!",
        "Commands": {
            "{CMD}SelfAll <On-Off>": {
                "Help": "To Turn On-Off Self On All Chats"
            },
            "{CMD}Self <On-Off>": {
                "Help": "To Turn On-Off Self In This Chat"
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "allchange": "**{STR} The Self Has Been {} In All Chats!**",
    "chatchange": "**{STR} The Self Has Been {} In This Chat!**",
}

@client.Command(command="SelfAll (On|Off)", active=False)
async def selfallmode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("SELFALL", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["allchange"].format(showchange))

@client.Command(command="Self (On|Off)", active=False)
async def selfmode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    selfchats = event.client.DB.get_key("SELFCHATS") or []
    chatid = event.chat_id
    if change == "ON":
        if chatid not in selfchats:
            selfchats.append(chatid)
            event.client.DB.set_key("SELFCHATS", selfchats)
    else:
        if chatid in selfchats:
            selfchats.remove(chatid)
            event.client.DB.set_key("SELFCHATS", selfchats)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["chatchange"].format(showchange))
