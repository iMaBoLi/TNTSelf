from TNTSelf import client
from telethon import Button
from bs4 import BeautifulSoup
import requests
import secrets
import os

__NAME__ = "Torob"
__INFO__ = {
    "Help": "To Search Products On Torob Site!",
    "Commands": {
        "{CMD}STorob <Query>": {
            "Help": "To Search On Torob",
            "Input": {
                "<Query>": "Query For Search"
            }
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notsearch": "**{STR} The iMDb Results For Query** ( `{}` ) **Is Not Founded!**",
    "imdbinfo": "**{STR} iMDb Link:** ( {} )\n\n**{STR} Title:** ( `{}` )\n**{STR} Production Year:** ( `{}` )\n\n**{STR} Actors:** ( `{}` )",
    "searchs": "**__{STR} The iMDb Contents Search For Query**__ ( `{}` ) **__Is Sended!**__",
}

def search_torob(query):
    url = f"https://torob.com/search/?query={query}"
    headers = {
        "User-Agent": client.UAGS(),
    }
    soup = BeautifulSoup(requests.get(url, headers=headers).text, "html.parser")
    return soup
    
@client.Command(command=r"STorob (.*)")
async def torobsearch(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1)[:70].strip()
    results = search_torob(query)
    open("file.txt", "w").write(str(results))
    await event.reply(file="file.txt")