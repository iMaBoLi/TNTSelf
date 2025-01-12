from TNTSelf import client
import requests

__INFO__ = {
    "Category": "Funs",
    "Name": "Joke",
    "Info": {
        "Help": "To Get Random Joke!",
        "Commands": {
            "{CMD}SJoke": {
                "Help": "To Get Joke",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "joke": "**{STR} Joke:**\n\n`{}`",
}

TOKEN = "595772:678419731ec23"

@client.Command(command="SJoke")
async def getjoke(event):
    await event.edit(client.STRINGS["wait"])
    jokelink = f"https://one-api.ir/joke/?token={TOKEN}"
    joke = requests.get(jokelink).json()["result"]
    text = client.getstrings(STRINGS)["joke"].format(joke)
    await event.edit(text=text)