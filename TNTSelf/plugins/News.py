from TNTSelf import client
from telethon import functions, types, Button
from TNTSelf.functions.newssite import *
import requests
from bs4 import BeautifulSoup
import os

__INFO__ = {
    "Category": "Tools",
    "Name": "News",
    "Info": {
        "Help": "To Get Iran News!",
        "Commands": {
            "{CMD}GNews":  {
                "Help": "To Get News",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "sites": "**❃ Select Which Site You Want To Get News:**",
    "services": "**❃ Select Which Category You Want To Get News:**\n\n**{STR} Site:** ( `{}` )",
    "notnews": "**{STR} The News For Site** ( `{}` ) **And Service** ( `{}` ) **Is Not Founded!**",
    "newsinfo": "**{STR} Title:** ( `{}` )\n**{STR} Publish Time:** ( `{}` )\n\n**{STR} Summary:** ( `{}` )\n\n\n**[{STR} Get Full Content]({})**",
    "sendnews": "**__{STR} The News From Site**__ ( `{}` ) **__And Service**__ ( `{}` ) **__Is Sended!**__",
    "completenews": "**__{STR} The News Is Sended!**__",
}

@client.Command(command="GNews")
async def getnews(event):
    await event.edit(client.STRINGS["wait"])
    chatid = event.chat_id
    res = await event.client.inline_query(client.bot.me.username, f"GetNewsSites:{chatid}")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern=r"GetNewsSites\:(.*)")
async def newssitesinline(event):
    chatid = event.pattern_match.group(1)
    
    text = client.getstrings(STRINGS)["sites"]
    
    buttons = []
    for site in SITES:
        sname = site.replace("-", " ")
        buttons.append(Button.inline(f"• {sname} •", data=f"GetServices:{chatid}:{site}"))
        
    buttons = list(client.functions.chunks(buttons, 2))

    answer = event.builder.article(
        title="• TNTSelf - News •",
        text=text,
        buttons=buttons,
    )
    await event.answer([answer])
    
@client.Callback(data=r"GetServices\:(.*)\:(.*)")
async def getservices(event):
    chatid = int(event.data_match.group(1).decode('utf-8'))
    site = str(event.data_match.group(2).decode('utf-8'))
    
    text = client.getstrings(STRINGS)["services"].format(site)
    
    buttons = []
    for service in SITES[site]:
        servicename = "• " + service + " •"
        servicetag = SITES[site][service]
        buttons.append(Button.inline(servicename, data=f"GetNews:{chatid}:{site}:{servicetag}"))

    buttons = list(client.functions.chunks(buttons, 2))

    await event.edit(text=text, buttons=buttons)
    
@client.Callback(data=r"GetNews\:(.*)\:(.*)\:(.*)")
async def getservices(event):
    chatid = int(event.data_match.group(1).decode('utf-8'))
    site = str(event.data_match.group(2).decode('utf-8'))
    service = str(event.data_match.group(3).decode('utf-8'))
    
    return await event.client.user.send_message(chatid, str(event.stringify()))
    
    await event.edit(client.STRINGS["wait"])
    
    NEWS = FUNCSITES[site](service)
    
    medias = []
    for news in NEWS:
        caption = client.getstrings(STRINGS)["newsinfo"].format(news["title"], (news["time"] or "-"), (news["summary"] or "-"), news["link"])
        try:
            thtitle = news["title"].replace(" ", "")[:10]
            thumb = event.client.user.PATH + f'NEWS-{site}-{thtitle}.jpg'
            thumburl = news["image"]
            await client.functions.download_file(thumburl, thumb)
        except:
            continue
        
        medias.append({"image": thumb, "caption": caption})
        
        if len(medias) >= 10:
            break
        
    if medias:
        photos = [img["image"] for img in medias]
        messages = await event.client.user.send_file(chatid, photos)
        for i, msg in enumerate(messages):
            caption = medias[i]["caption"]
            await msg.edit(caption)
            try:
                os.remove(medias[i]["image"])
            except:
                pass
        await messages[0].reply(client.getstrings(STRINGS)["sendnews"].format(site, service))
        await event.edit(client.getstrings(STRINGS)["completenews"])
    else:
        text = client.getstrings(STRINGS)["notnews"].format(site, service)
        await event.edit(text=text)