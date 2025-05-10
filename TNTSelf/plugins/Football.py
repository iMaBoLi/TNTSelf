from TNTSelf import client
from telethon import Button
import requests
from bs4 import BeautifulSoup
import json
import os

from PIL import Image, ImageDraw, ImageFont

def create_table_image(data, output_file):
    headers = ['Team', 'Rank', 'Played', 'Wins', 'Draws', 'Losses', 'GD', 'Points']
    columns = ['name', 'idx', 'played', 'wins', 'draws', 'losses', 'goalConDiff', 'pts']
    font_size = 50
    row_height = 40
    padding = 5
    line_width = 2
    bg_color = (240, 240, 240)
    header_bg = (0, 120, 180)
    row_bg = [(255, 255, 255), (220, 230, 240)]
    text_color = (0, 0, 0)
    header_text_color = (255, 255, 255)
    shadow_color = (100, 100, 100)

    widths = {h: len(h) * 10 for h in headers}
    for row in data:
        for h, c in zip(headers, columns):
            value = str(row.get(c, ''))
            widths[h] = max(widths[h], len(value) * 10)

    total_width = sum(widths.values()) + (len(headers) + 1) * line_width + 2 * padding
    total_height = (len(data) + 1) * row_height + 2 * padding

    image = Image.new('RGB', (total_width, total_height), bg_color)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()

    x = padding
    draw.rectangle((0, 0, total_width, row_height), fill=header_bg)
    for h in headers:
        draw.line((x, 0, x, total_height), fill='black', width=line_width)
        text_x, text_y = x + widths[h] / 2, row_height / 2
        draw.text((text_x + 1, text_y + 1), h, font=font, fill=shadow_color, anchor="mm")
        draw.text((text_x, text_y), h, font=font, fill=header_text_color, anchor="mm")
        x += widths[h] + line_width
    draw.line((x, 0, x, total_height), fill='black', width=line_width)

    for i, row in enumerate(data):
        y = (i + 1) * row_height
        draw.rectangle((0, y, total_width, y + row_height), fill=row_bg[i % 2])
        x = padding
        for h, c in zip(headers, columns):
            value = str(row.get(c, ''))
            text_x, text_y = x + widths[h] / 2, y + row_height / 2
            draw.text((text_x + 1, text_y + 1), value, font=font, fill=shadow_color, anchor="mm")
            draw.text((text_x, text_y), value, font=font, fill=text_color, anchor="mm")
            x += widths[h] + line_width
        draw.line((0, y, total_width, y), fill='black', width=line_width)

    image.save(output_file, quality=95)

INFO = {
    "Category": "Usage",
    "Name": "Football",
    "Info": {
        "Help": "To View Football Matches And Leagues Informations!",
        "Commands": {
            "{CMD}SFoot": {
                "Help": "Get Football Panel",
            },
        },
    },
}
client.functions.AddInfo(INFO)

STRINGS = {
    "leagues": "**{STR} Select Which League You Want To Get Details:**",
    "leagueparts": "**{STR} Select Which League Part You Want To Get:**\n\n**{STR} League:** ( `{}` )",
    "leaguetable": "**{STR} Table League Of:** ( `{}` )\n\n",
    "actionpage": "**{STR} Select Which Action Mode You Want Turn On-Off:**",
    "filterpvpage": "**{STR} Select Which Media Filter For Your Pv You Want Turn On-Off:**",
    "closefoot":  "**☻︎ The Football Panel Successfuly Closed!**",
}
LEAGUES = {
    "UCL": {"code": "42", "name": "Champions League"},
    "PL": {"code": "47", "name": "Premier League"},
    "LL": {"code": "87", "name": "La Liga"},
    "SA": {"code": "55", "name": "Serie A"},
    "BL": {"code": "54", "name": "Bundesliga"},
    "L1": {"code": "53", "name": "Ligue 1"},
    "ACL": {"code": "525", "name": "AFC Champions League"},
    "IPL": {"code": "523", "name": "Iran Pro League"},
    "SPL": {"code": "536", "name": "Saudi Pro League"},
}

def get_league_data(leagueid, rdata):
    url = f"https://www.fotmob.com/leagues/{leagueid}"
    headers = {
        "User-Agent": client.UAGS()
    }
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, "html.parser")

    scripttag = soup.find("script", id="__NEXT_DATA__")
    result = json.loads(scripttag.string)

    props = result["props"]["pageProps"]
    
    if rdata == "table":
        data = props["table"][0]["data"]["table"]["all"]
        return data
    elif rdata == "transfers":
        data = props["transfers"]["data"][0]
        return data
    elif rdata == "topplayers":
        data = props["topPlayers"]["byRating"]["players"]
        return data
    elif rdata == "topgoals":
        data = props["topPlayers"]["byGoals"]["players"]
        return data
    elif rdata == "topassist":
        data = props["topPlayers"]["byAssists"]["players"]
        return data
    return props
    
PARTS = {
    "table": "• Table 📊",
    "transfers": "• Transfers 🔁",
    "topplayers": "• Top Players 🥇",
    "topgoals": "• Top Scorers ⚽",
    "topassist": "• Top Assists ⚽",
}
    
@client.Command(command="SFoot")
async def getfootballpanel(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "Football")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="Football")
async def leaguespanel(event):
    text = client.getstrings(STRINGS)["leagues"]
    buttons = []
    for league in LEAGUES:
        name = "• " + LEAGUES[league]["name"] + " •"
        buttons.append(Button.inline(name, data=f"GetLeague:{league}"))
    buttons = list(client.functions.chunks(buttons, 2))
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseFoot")])
    await event.answer([event.builder.article("TNTSelf - Football", text=text, buttons=buttons)])

@client.Callback(pattern="GetFootball")
async def getleaguespanel(event):
    text = client.getstrings(STRINGS)["leagues"]
    buttons = []
    for league in LEAGUES:
        name = "• " + LEAGUES[league]["name"] + " •"
        buttons.append(Button.inline(name, data=f"GetLeague:{league}"))
    buttons = list(client.functions.chunks(buttons, 2))
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseFoot")])
    await event.edit(text, buttons=buttons)
    
@client.Callback(data=r"GetLeague\:(.*)")
async def leaguedetails(event):
    league = event.data_match.group(1).decode("utf-8")
    leaguename = LEAGUES[league]["name"]
    text = client.getstrings(STRINGS)["leagueparts"].format(leaguename)
    buttons = []
    for part in PARTS:
        pname = PARTS[part]
        buttons.append(Button.inline(pname, data=f"GetPart:{league}:{part}"))
    buttons = client.functions.chunker(buttons, [1,2,2])
    buttons.append([Button.inline(client.STRINGS["inline"]["Back"], data="GetFootball"), Button.inline(client.STRINGS["inline"]["Close"], data="CloseFoot")])
    await event.edit(text, buttons=buttons, file=None, force_document=False)
    
@client.Callback(data=r"GetPart\:(.*)\:(.*)")
async def leagueparts(event):
    league = event.data_match.group(1).decode("utf-8")
    part = event.data_match.group(2).decode("utf-8")
    leaguename = LEAGUES[league]["name"]
    leagueid = LEAGUES[league]["code"]
    
    result = get_league_data(leagueid, part)
    
    file = None
    
    if part == "table":
        text = client.getstrings(STRINGS)["leaguetable"].format(leaguename)
        filename = event.client.user.PATH + f"Table-{league}.png"
        create_table_image(result, filename)
        if os.path.exists(filename):
            file = filename
        
    buttons = [
        [Button.inline(client.STRINGS["inline"]["Back"], data=f"GetLeague:{league}")],
        [Button.inline(client.STRINGS["inline"]["Close"], data="CloseFoot")]
    ]
    await event.edit(text, buttons=buttons, file=file)
    if file:
        os.remove(file)

@client.Callback(data="CloseFoot")
async def closefoot(event):
    await event.edit(text=client.getstrings(STRINGS)["closefoot"])