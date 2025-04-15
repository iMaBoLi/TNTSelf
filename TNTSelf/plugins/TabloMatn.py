from TNTSelf import client
from jdatetime import datetime
import requests
import os

__INFO__ = {
    "Category": "Funs",
    "Name": "Tablo",
    "Info": {
        "Help": "To Write Your Text In Tablo!",
        "Commands": {
            "{CMD}STablo <Text>": {
                "Help": "To Write Text",
                "Input": {
                    "<City>": "Your Text",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

@client.Command(command=r"STablo ([\s\S]*)")
async def writetablo(event):
    await event.edit(client.STRINGS["wait"])
    texts = event.pattern_match.group(1).split(" ")[:50]
    stext = ""
    for line in client.functions.chunks(texts, 5):
        ltext = ""
        for ntext in line:
            ltext += f"{ntext} "
        stext += f"{ltext}\n"
    finaltext = """
    ‎|￣￣￣￣￣￣￣￣￣￣￣￣￣|\n\n
    """
    finaltext += stext
    finaltext += """
    ‎|____＿＿＿＿＿＿＿＿＿＿＿|
‎                    \ (•_•) / 
‎                      \      / 
‎                       ——
‎                       |  |  |
‎                       |_   |_
    """
    await event.edit(finaltext)