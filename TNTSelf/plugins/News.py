from TNTSelf import client
from telethon import functions, types, Button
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
    "services": "**❃ Select Which Category You Want To Get News:**",
    "newsinfo": "**{STR} Title:** ( `{}` )\n**{STR} Publish Time:** ( `{}` )\n\n**{STR} Summary:** ( `{}` )\n\n\n**[{STR} Get Full Content]({})**",
}

def tasnim_news(serviceid):
    if serviceid != "0":
        url = f"https://www.tasnimnews.com/fa/service/{serviceid}"
    else:
        url = "https://www.tasnimnews.com/fa"
        
    headers = {
        "User-Agent": client.UAGS(),
    }
    
    response = requests.get(url, headers=headers)
    
    soup = BeautifulSoup(response.text, "html.parser")
    articles = soup.select("article.list-item")

    news_list = []

    for article in articles:
        link_tag = article.find("a", href=True)
        title_tag = article.find("h2", class_="title")
        summary_tag = article.find("h4", class_="lead")
        time_tag = article.find("time")
        img_tag = article.find("img")
        
        news = {
            "title": title_tag.get_text(strip=True) if title_tag else "",
            "summary": summary_tag.get_text(strip=True) if summary_tag else "",
            "time": time_tag.get_text(strip=True) if time_tag else "",
            "link": f"https://www.tasnimnews.com{link_tag['href']}" if link_tag else "",
            "image": img_tag["src"] if img_tag else ""
        }

        news_list.append(news)

    return news_list

SERVICES = {
    "All": "0",
    "Political": "1",
    "Sports": "3",
    "Social": "2",
    "Economic": "7",
    "Culture": "4",
    "Markets": "1407",
    "Media": "9",
    "Provinces": "6",
    "International": "8",
    "Space and astronomy": "1486",
}

@client.Command(command="GNews")
async def tasnews(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "GetNewsServices")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern=r"GetNewsServices")
async def tasnimservicesinline(event):
    text = client.getstrings(STRINGS)["services"]
    
    buttons = []
    for service in SERVICES:
        sharename = "• " + service + " •"
        sharetext = "@" + client.bot.me.username + "+" + "GetNews:" + SERVICES[service]
        shareurl = f"http://t.me/share/text?text={sharetext}"
        buttons.append(Button.url(sharename, url=shareurl))

    buttons = list(client.functions.chunks(buttons, 2))

    answer = event.builder.article(
        title="• TNTSelf - News •",
        text=text,
        buttons=buttons,
    )
    await event.answer([answer])
    
@client.Inline(pattern=r"GetNews\:(.*)")
async def tasnimservicesinline(event):
    serviceid = event.pattern_match.group(1)
    
    NEWS = tasnim_news(serviceid)
    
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