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
            "{CMD}Status": {
                "Help": "To Get Self Status"
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "allchange": "**{STR} The Self Has Been {} In All Chats!**",
    "chatchange": "**{STR} The Self Has Been {} In This Chat!**",
    "selfstatus": "**{STR} Self Status:**\n\n  **• Self All:** ( `{}` )\n  **• Self In Chat:** ( `{}` )",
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
    if change == "OFF":
        if chatid not in selfchats:
            selfchats.append(chatid)
            event.client.DB.set_key("SELFCHATS", selfchats)
    else:
        if chatid in selfchats:
            selfchats.remove(chatid)
            event.client.DB.set_key("SELFCHATS", selfchats)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["chatchange"].format(showchange))

@client.Command(command="Status", active=False)
async def selfstatus(event):
    await event.edit(client.STRINGS["wait"])
    selfall = event.client.DB.get_key("SELFALL") or "ON"
    selfchats = event.client.DB.get_key("SELFCHATS") or []
    allmode = client.STRINGS["inline"]["On"] if selfall == "ON" else client.STRINGS["inline"]["Off"]
    chatmode = client.STRINGS["inline"]["On"] if event.chat_id not in selfchats else client.STRINGS["inline"]["Off"]
    await event.edit(client.getstrings(STRINGS)["selfstatus"].format(allmode, chatmode))