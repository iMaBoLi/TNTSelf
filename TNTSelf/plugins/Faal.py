from TNTSelf import client
import requests

__INFO__ = {
    "Category": "Funs",
    "Name": "Faal",
    "Info": {
        "Help": "To Get Random Faal!",
        "Commands": {
            "{CMD}SFaal": {
                "Help": "To Get Faal",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "faal": "**{STR} Title:** ( `{}` )\n\n**{STR} Faal:**\n`{}`\n\n**{STR} Meaning:**\n`{}`",
}

TOKEN = "595772:678419731ec23"

@client.Command(command="SFaal")
async def getfaal(event):
    await event.edit(client.STRINGS["wait"])
    faallink = f"https://one-api.ir/hafez/?token={TOKEN}"
    faal = requests.get(faallink).json()["result"]
    rfaal = ""
    row = 1
    for line in faal["RHYME"].split("\n"):
        if round(row % 2.00) == 0:
            rfaal += "     " + line + "\n"
        else:
            rfaal += line + "\n"
        if round(row % 15.00) == 0: continue
        row += 1
    text = client.getstrings(STRINGS)["faal"].format(faal["TITLE"], rfaal, faal["MEANING"])
    await event.edit(text=text)