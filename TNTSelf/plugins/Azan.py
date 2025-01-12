from TNTSelf import client
from jdatetime import datetime
import requests
import os

__INFO__ = {
    "Category": "Funs",
    "Name": "Azan",
    "Info": {
        "Help": "To Get Azan Time In City!",
        "Commands": {
            "{CMD}SAzan <City>": {
                "Help": "To Get Azan Time",
                "Input": {
                    "<City>": "City Name ( Farsi )",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "notcity": "**{STR} The City With Name** ( `{}` ) **Is Not Founded!**",
    "azan": "**{STR} City:** ( `{}` )\n**{STR} Date:** ( `{}` )\n\n  **• Azan Sobh:** ( `{}` )\n  **• Toloe Aftab:** ( `{}` )\n  **• Azan Zohr:** ( `{}` )\n  **• Ghorob Aftab:** ( `{}` )\n  **• Azan Maghreb:** ( `{}` )\n  **• Nime Shab:** ( `{}` )",
}

TOKEN = "595772:678419731ec23"

@client.Command(command="SAzan (.*)")
async def getpoem(event):
    await event.edit(client.STRINGS["wait"])
    city = event.pattern_match.group(1)
    azanlink = f"https://one-api.ir/owghat/?token={TOKEN}&city={city}&en_num=true"
    azan = requests.get(azanlink).json()
    if azan["status"] != 200:
        return await event.edit(client.getstrings(STRINGS)["notcity"].format(city))
    azan = azan["result"]
    jtime = datetime.now()
    date = jtime.strftime("%Y") + "/" + azan["month"] + "/" + azan["day"]
    text = client.getstrings(STRINGS)["azan"].format(azan["city"], date, azan["azan_sobh"], azan["toloe_aftab"], azan["azan_zohre"], azan["ghorob_aftab"], azan["azan_maghreb"], azan["nime_shabe_sharie"])
    await event.edit(text=text)