from TNTSelf import client
import requests

__INFO__ = {
    "Category": "Funs",
    "Name": "Poem",
    "Info": {
        "Help": "To Get Random Poem And Faal!",
        "Commands": {
            "{CMD}SPoem": {
                "Help": "To Get Random Poem",
            },
            "{CMD}SFaal": {
                "Help": "To Get Random Faal",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "poem": "**{STR} Your Random {}:**\n**{STR} Source:** ( `{}` )\n\n`{}`"
}

@client.Command(command="S(Poem|Faal)")
async def getpoem(event):
    await event.edit(client.STRINGS["wait"])
    ptype = event.pattern_match.group(1).title()
    if ptype == "Poem":
        poem = requests.get("https://ganjgah.ir/api/ganjoor/poem/random").json()
    else:
        poem = requests.get("https://ganjgah.ir/api/ganjoor/hafez/faal").json()
    rpoem = ""
    row = 1
    for line in poem["plainText"].split("\n"):
        if round(row % 2.00) == 0:
            rpoem += "     " + line + "\n\n"
        else:
            rpoem += line + "\n"
        row += 1
    text = client.getstrings(STRINGS)["poem"].format(ptype, poem["fullTitle"], rpoem)
    await event.edit(text=text)