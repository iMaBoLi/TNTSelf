from TNTSelf import client

__NAME__ = "Auto Leave"
__INFO__ = {
    "Help": "To Manage Auto Leave To Joined Chats!",
    "Commands": {
        "{CMD}AutoLeave <On-Off>": {
            "Help": "To Turn On-Off Auto Leave"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Auto Leave Mode Has Been {}!**",
    "autoleave": "**{STR} The Auto Leave Leaved You From New Joined Chat!**\n\n**֍ ChatID:** ( `{}` )\n**֍ Username:** ( `{}` )"
}

@client.Command(command="AutoLeave (On|Off)")
async def autoleavemode(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("AUTOLEAVE_MODE", change)
    schange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(schange))
    
@client.MemberUpdate()
async def autoleave(event):
    if event.user_joined or event.added_by:
        aleavemode = event.client.DB.get_key("AUTOLEAVE_MODE") or "OFF"
        if aleavemode == "ON" and event.is_self:
            try:
                chat = await event.get_chat()
                await event.client.leave_chat(chat.id)
                text = client.getstrings(STRINGS)["autoleave"].format(chat.id, (chat.username or chat.title))
                await event.client.send_message(event.client.REALM, text)
            except:
                pass