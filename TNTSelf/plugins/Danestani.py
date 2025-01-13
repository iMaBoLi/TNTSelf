from TNTSelf import client
import requests

__INFO__ = {
    "Category": "Funs",
    "Name": "Danestani",
    "Info": {
        "Help": "To Get Random Danestani!",
        "Commands": {
            "{CMD}SDan": {
                "Help": "To Get Danestani",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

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