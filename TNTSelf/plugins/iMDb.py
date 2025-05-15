from TNTSelf import client
from telethon import Button
from bs4 import BeautifulSoup
import requests
import secrets
import os

__INFO__ = {
    "Category": "Usage",
    "Name": "iMDb",
    "Info": {
        "Help": "To Search Movies On iMDb Site!",
        "Commands": {
            "{CMD}SiMDb <Query>": {
                "Help": "To Search On iMDb",
                "Input": {
                    "<Query>": "Query For Search",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "notsearch": "**{STR} The iMDb Results For Query** ( `{}` ) **Is Not Founded!**",
    "imdbinfo": "**{STR} iMDb Link:** ( {} )\n\n**{STR} Title:** ( `{}` )\n**{STR} Production Year:** ( `{}` )\n\n**{STR} Actors:** ( `{}` )",
    "searchs": "**__{STR} The iMDb Contents Search For Query**__ ( `{}` ) **__Is Sended!**__",
}

def search_imdb(query):
    url = f"https://www.imdb.com/find/?q={query}&s=tt&ttype=ft"
    headers = {
        "User-Agent": client.UAGS(),
    }
    soup = BeautifulSoup(requests.get(url, headers=headers).text, "html.parser")
    results = []
    
    for item in soup.find_all("a", class_="ipc-metadata-list-summary-item__t"):
        parent = item.find_parent("li")
        year = parent.find("span", class_="ipc-metadata-list-summary-item__li").text.strip() if parent and parent.find("span", class_="ipc-metadata-list-summary-item__li") else "-"
        actor_span = parent.find("span", class_="ipc-metadata-list-summary-item__li ipc-btn--not-interactable")
        actors = actor_span.text.strip() if actor_span else "-"
        img = parent.find_previous("img", class_="ipc-image") if parent else None
        poster = img["src"] if img and "src" in img.attrs else ""
        if item["href"] and poster:
            results.append({
                "title": item.text.strip(),
                "year": year,
                "url": f'https://www.imdb.com{item["href"]}',
                "actors": actors,
                "poster": poster,
            })
    
    return results
    
@client.Command(command=r"SAparat (.*)")
async def aparatsearch(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1)[:70].strip()

    results = search_imdb(query)
    
    if not results:
        return await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))
        
    medias = []
    for result in results:
        caption = client.getstrings(STRINGS)["imdbinfo"].format(result["url"], result["title"], result["year"], result["actors"])
        
        token = secrets.token_hex(nbytes=5)

        thumb = event.client.PATH + f'IMDBTHUMB-{token}.jpg'
        thumburl = result["poster"]
        await client.functions.download_file(thumburl, thumb)
        
        medias.append({"image": thumb, "caption": caption})
        
        if len(medias) >= 10:
            break
        
    if medias:
        photos = [img["image"] for img in medias]
        messages = await event.client.send_file(event.chat_id, photos)
        for i, msg in enumerate(messages):
            caption = medias[i]["caption"]
            await msg.edit(caption)
            os.remove(medias[i]["image"])
        await messages[0].reply(client.getstrings(STRINGS)["searchs"].format(query))
        await event.delete()
    else:
        text = client.getstrings(STRINGS)["notsearch"].format(query)
        await event.edit(text)