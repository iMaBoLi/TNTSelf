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
    "newsinfo": "**{STR} Title:** ( `{}` )\n**{STR} Publish Time:** ( `{}` )\n\n**{STR} Summary:** ( `{}` )\n\n\n**[{STR} Get Full Content]({})**",
}

@client.Command(command="GNews")
async def getnews(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "GetNewsSites")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern=r"GetNewsSites")
async def newssitesinline(event):
    text = client.getstrings(STRINGS)["sites"]
    
    buttons = []
    for site in SITES:
        sname = site.replace("-", " ")
        buttons.append(Button.inline(f"• {sname} •", data=f"GetServices:{site}"))
        
    buttons = list(client.functions.chunks(buttons, 2))

    answer = event.builder.article(
        title="• TNTSelf - News •",
        text=text,
        buttons=buttons,
    )
    await event.answer([answer])
    
@client.Callback(data=r"GetServices\:(.*)")
async def getservices(event):
    site = str(event.data_match.group(1).decode('utf-8'))
    text = client.getstrings(STRINGS)["services"].format(site)
    
    buttons = []
    for service in SITES[site]:
        sharename = "• " + service + " •"
        sharetext = "@" + client.bot.me.username + "+" + "GetNews:" + site + ":" + SITES[site][service]
        shareurl = f"http://t.me/share/text?text={sharetext}"
        buttons.append(Button.url(sharename, url=shareurl))

    buttons = list(client.functions.chunks(buttons, 2))

    await event.edit(text=text, buttons=buttons)
    
@client.Inline(pattern=r"GetNews\:(.*)\:(.*)")
async def newsinline(event):
    site = event.pattern_match.group(1)
    service = event.pattern_match.group(1)
    
    NEWS = FUNCSITES[site](service)
    
    answers = []
    for news in NEWS:
        text = client.getstrings(STRINGS)["newsinfo"].format(news["title"], news["time"], news["summary"], news["link"])

        thumb = types.InputWebDocument(news["image"], 0, "image/jpg", []) if news["image"] else None

        answer = event.builder.article(
            title=news["title"],
            description=news["time"],
            text=text,
            thumb=thumb,
        )
        answers.append(answer)
    await event.answer(answers)