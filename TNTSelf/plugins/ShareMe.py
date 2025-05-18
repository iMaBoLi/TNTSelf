from TNTSelf import client
from telethon import types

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
    contact = types.InputMediaContact(phone_number=event.client.me.phone or "", first_name=event.client.me.first_name or "", last_name=event.client.me.last_name or "", vcard="0")
    await event.client.send_file(event.chat_id, contact)
    await event.delete()