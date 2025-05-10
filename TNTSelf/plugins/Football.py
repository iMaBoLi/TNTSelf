from TNTSelf import client
from telethon import Button
import requests
from bs4 import BeautifulSoup
import json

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
    "leaguetable": "**{STR} Table Of League:** ( `{}` )\n\n",
    "leaguematches": "**{STR} Matches Of League:** ( `{}` )\n\n",
    "leaguetransfers": "**{STR} Player Transfers Of League:** ( `{}` )\n\n",
    "leaguetopplayers": "**{STR} Top Players Of League:** ( `{}` )\n\n",
    "leaguetopgoals": "**{STR} Top Scorers Of League:** ( `{}` )\n\n",
    "leaguetopassist": "**{STR} Top Assists Of League:** ( `{}` )\n\n",
    "nopart": "**{STR} This Part Information For League** ( `{}` ) **Is Not Available!**",
    "closefoot":  "**☻︎ The Football Panel Successfuly Closed!**",
}
LEAGUES = {
    "FWC": {"code": "77", "name": "World Cup"},
    "FCWC": {"code": "78", "name": "World Cup (Clubs)"},
    "UCL": {"code": "42", "name": "Champions League"},
    "EACL": {"code": "73", "name": "Europa League"},
    "PL": {"code": "47", "name": "Premier League"},
    "LL": {"code": "87", "name": "La Liga"},
    "SA": {"code": "55", "name": "Serie A"},
    "BL": {"code": "54", "name": "Bundesliga"},
    "L1": {"code": "53", "name": "Ligue 1"},
    "LP": {"code": "61", "name": "Liga Portugal"},
    "SAB": {"code": "268", "name": "Serie A (BR)"},
    "BLA": {"code": "38", "name": "Bundesliga (Aus)"},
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
        data = props.get("table", {})
        if data:
            data = data[0].get("data", {}).get("table", {}).get("all", [])
        return data
    elif rdata == "matches":
        data = props.get("matches", {}).get("allMatches", [])
        data.reverse()
        return data
    elif rdata == "transfers":
        data = props.get("transfers", {})
        if data:
            data = data.get("data", [])
        return data
    elif rdata == "topplayers":
        data = props.get("overview", {}).get("topPlayers", {}).get("byRating", {}).get("players", [])
        return data
    elif rdata == "topgoals":
        data = props.get("overview", {}).get("topPlayers", {}).get("byGoals", {}).get("players", [])
        return data
    elif rdata == "topassist":
        data = props.get("overview", {}).get("topPlayers", {}).get("byAssists", {}).get("players", [])
        return data
    return props
    
PARTS = {
    "table": "• Table 📊",
    "matches": "• Matches 🎮",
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
    buttons = client.functions.chunker(buttons, [1,2])
    buttons.append([Button.inline(client.STRINGS["inline"]["Close"], data="CloseFoot")])
    await event.answer([event.builder.article("TNTSelf - Football", text=text, buttons=buttons)])

@client.Callback(pattern="GetFootball")
async def getleaguespanel(event):
    text = client.getstrings(STRINGS)["leagues"]
    buttons = []
    for league in LEAGUES:
        name = "• " + LEAGUES[league]["name"] + " •"
        buttons.append(Button.inline(name, data=f"GetLeague:{league}"))
    buttons = client.functions.chunker(buttons, [1,2])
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
    buttons = client.functions.chunker(buttons, [1,2,1,2])
    buttons.append([Button.inline(client.STRINGS["inline"]["Back"], data="GetFootball"), Button.inline(client.STRINGS["inline"]["Close"], data="CloseFoot")])
    await event.edit(text, buttons=buttons)
    
@client.Callback(data=r"GetPart\:(.*)\:(.*)")
async def leagueparts(event):
    league = event.data_match.group(1).decode("utf-8")
    part = event.data_match.group(2).decode("utf-8")
    leaguename = LEAGUES[league]["name"]
    leagueid = LEAGUES[league]["code"]
    
    result = get_league_data(leagueid, part)
    
    if not result:
        text = client.getstrings(STRINGS)["nopart"].format(leaguename)
        
    elif part == "table":
        text = client.getstrings(STRINGS)["leaguetable"].format(leaguename)
        for i, team in enumerate(result):
            text += f'''**{i+1} -** `{team["name"]}` - ( `{team["pts"]} PT's` ) [ `{team["goalConDiff"]}` ]\n'''
            
    elif part == "matches":
        text = client.getstrings(STRINGS)["leaguematches"].format(leaguename)
        for i, match in enumerate(result):
            if match["status"]["finished"] and match["status"].get("scoreStr"):
                text += f'**{i+1} -** [`{match["home"]["name"]}`] ( `{match["status"]["scoreStr"]}` ) [`{match["away"]["name"]}`] • |`{match["round"].title()}`|\n\n'
            else:
                text += f'**{i+1} -** [`{match["home"]["name"]}`] **VS** [`{match["away"]["name"]}`] • |`{match["round"].title()}`|\n\n'
            if i >= 14:
                break

    elif part == "transfers":
        text = client.getstrings(STRINGS)["leaguetransfers"].format(leaguename)
        for i, ptrans in enumerate(result):
            text += f'**{i+1} -** `{ptrans["name"]}` - ( `{ptrans["fromClub"]}` >>> `{ptrans["toClub"]}` )\n\n'
            if i >= 14:
                break

    elif part == "topplayers":
        text = client.getstrings(STRINGS)["leaguetopplayers"].format(leaguename)
        for i, player in enumerate(result):
            text += f'**{i+1} -** `{player["name"]}` - ( `{player["teamName"]}` ) [ `{player["rating"]}` ]\n\n'
            
    elif part == "topgoals":
        text = client.getstrings(STRINGS)["leaguetopgoals"].format(leaguename)
        for i, player in enumerate(result):
            text += f'**{i+1} -** `{player["name"]}` - ( `{player["teamName"]}` ) [ `{player["goals"]}` ]\n\n'
            
    elif part == "topassist":
        text = client.getstrings(STRINGS)["leaguetopassist"].format(leaguename)
        for i, player in enumerate(result):
            text += f'**{i+1} -** `{player["name"]}` - ( `{player["teamName"]}` ) [ `{player["assists"]}` ]\n\n'
            
    buttons = [[Button.inline(client.STRINGS["inline"]["Back"], data=f"GetLeague:{league}"), Button.inline(client.STRINGS["inline"]["Close"], data="CloseFoot")]]
    await event.edit(text, buttons=buttons)

@client.Callback(data="CloseFoot")
async def closefoot(event):
    await event.edit(text=client.getstrings(STRINGS)["closefoot"])