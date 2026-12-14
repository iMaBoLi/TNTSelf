from TNTSelf import client

__NAME__ = "Anti Edit"
__INFO__ = {
    "Help": "To Delete Edited Messages And Send Whitout Edit!",
    "Commands": {
        "{CMD}AntiEdit <On-Off>": {
            "Help": "To Turn On-Off Anti Edit"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Anti Edit Mode Has Been {}!**"
}

@client.Command(command="AntiEdit (On|Off)")
async def setantiedit(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("ANTIEDIT_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

@client.Command(checkCmd=True)
async def antiedit(event):
    if not event.edit_date: return
    antimode = event.client.DB.get_key("ANTIEDIT_MODE") or "OFF"
    if antimode == "ON":
        getmsg = await event.client.get_messages(event.chat_id, ids=event.id)
        await event.client.send_copy(event.chat_id, getmsg, reply_to=getmsg.reply_to_message_id)
        await event.delete()