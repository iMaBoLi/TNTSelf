from TNTSelf import client

__NAME__ = "Share Me"
__INFO__ = {
    "Help": "To Share My Account Contact!",
    "Commands": {
        "{CMD}ShareMe": {
            "Help": "To Share Contact"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

@client.Command(command="ShareMe")
async def shareme(event):
    await event.edit(client.STRINGS["wait"])
    me = event.client.me
    await event.client.send_contact(
        event.chat_id, me.phone_number or "", me.first_name or "", me.last_name or ""
    )
    await event.delete()
