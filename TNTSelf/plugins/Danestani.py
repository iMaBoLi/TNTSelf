from TNTSelf import client
import requests

__NAME__ = "Danestani"
__INFO__ = {
    "Help": "To Get Random Danestani!",
    "Commands": {
        "{CMD}SDan": {
            "Help": "To Get Danestani"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "danestani": "**{STR} Danestani:**\n\n`{}`",
}

TOKEN = "595772:678419731ec23"

@client.Command(command="SDan")
async def getdan(event):
    await event.edit(client.STRINGS["wait"])
    danestanilink = f"https://one-api.ir/danestani/?token={TOKEN}"
    danestani = requests.get(danestanilink).json()["result"]["Content"]
    text = client.getstrings(STRINGS)["danestani"].format(danestani)
    await event.edit(text=text)