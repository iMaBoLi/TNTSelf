from TNTSelf import client

__NAME__ = "Poker"
__INFO__ = {
    "Help": "To Setting Send Poker Sticker To Pokers!",
    "Commands": {
        "{CMD}Poker <On-Off>": {},
        "{CMD}PokerAll <On-Off>": {}
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "pokerall": "**{STR} The Poker Mode Has Been {}!**",
    "pokerchat": "**{STR} The Poker Mode For This Chat Has Been {}!**"
}

@client.Command(command="Poker (On|Off)")
async def pokerchat(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    acChats = event.client.DB.get_key("POKER_CHATS") or []
    chatid = event.chat_id
    if change == "ON":
        if chatid not in acChats:
            acChats.append(chatid)
            event.client.DB.set_key("POKER_CHATS", acChats)
    else:
        if chatid in acChats:
            acChats.remove(chatid)
            event.client.DB.set_key("POKER_CHATS", acChats)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["pokerchat"].format(showchange))

@client.Command(command="PokerAll (On|Off)")
async def pokerall(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("POKER_ALL", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["pokerall"].format(showchange))
 
@client.Command(onlysudo=False, allowedits=False)
async def poker(event):
    if event.is_sudo or event.is_bot or not event.text or "😐" not in event.text: return
    # POKER_ALL is the key the control panel toggles (POKER_MODE was the old name).
    pomode = event.client.DB.get_key("POKER_ALL") or event.client.DB.get_key("POKER_MODE") or "OFF"
    pochats = event.client.DB.get_key("POKER_CHATS") or []
    if pomode == "ON" or event.chat_id in pochats:
        await event.reply("😐")