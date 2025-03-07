import requests
from telethon import Button
from TNTSelf import client

INFO = {
    "Category": "Football",
    "Name": "FootballLeagues",
    "Info": {
        "Help": "View Football League Information!",
        "Commands": {
            "{CMD}Leagues": {
                "Help": "Show Football Leagues Panel",
            },
        },
    },
}
client.functions.AddInfo(INFO)

# Replace with your API key from football-data.org
API_KEY = "961e1b29aa7d40fdbf4aac14a291ef3b"  # <---------------------  PUT YOUR API KEY HERE

BASE_URL = "https://api.football-data.org/v4"

LEAGUES = {
    "Premier League": {"code": "PL", "name": "Premier League"},  # Use code not ID, as required by the API
    "La Liga": {"code": "PD", "name": "La Liga"},
    "Serie A": {"code": "SA", "name": "Serie A"},
    "Bundesliga": {"code": "BL1", "name": "Bundesliga"},
    "Ligue 1": {"code": "FL1", "name": "Ligue 1"},
    "Champions League": {"code": "CL", "name": "Champions League"}
}

def fetch_data(endpoint, params=None):
    headers = {"X-Auth-Token": API_KEY}
    response = requests.get(f"{BASE_URL}/{endpoint}", headers=headers, params=params)
    if response.status_code == 200:
        return response.json()
    else:
        print(f"API Error: {response.status_code} - {response.text}")  # Log the error
        return None

@client.Command(command="Leagues")
async def getleagues(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "FootballLeagues")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="Panel\\:(.*)\\:(.*)")
async def leagues_panel(event):
    text = "⚽ Select a league to view its details:"
    buttons = [
        [Button.inline(name, data=f"League:{code}")] for name, info in LEAGUES.items() for code in [info["code"]]
    ]
    buttons.append([Button.inline("Close", data="ClosePanel")])
    await event.answer([event.builder.article("TNTSelf - Football Leagues", text=text, buttons=buttons)])

@client.Callback(data=r"League\:(.*)")
async def league_details(event):
    league_code = event.data_match.group(1).decode('utf-8')
    league_name = next(name for name, info in LEAGUES.items() if info["code"] == league_code)

    buttons = [
        [Button.inline("📊 Table", data=f"Table:{league_code}"),
         Button.inline("📅 Fixtures", data=f"Fixtures:{league_code}")],
        [Button.inline("🔴 Live Scores", data=f"Live:{league_code}"),
         Button.inline("⚽ Top Scorers", data=f"Scorers:{league_code}")],
        [Button.inline("⬅️ Back", data="BackToLeagues")]
    ]

    await event.edit(f"⚽ {league_name} - Select an option:", buttons=buttons)

@client.Callback(data=r"Table\:(.*)")
async def league_table(event):
    league_code = event.data_match.group(1).decode('utf-8')
    league_name = next(name for name, info in LEAGUES.items() if info["code"] == league_code)
    data = fetch_data(f"competitions/{league_code}/standings")

    if data and data.get("standings"):
        table_string = ""
        for standing in data["standings"][0]["table"]: #data["standings"]:  # Iterate through each standing
            team_name = standing["team"]["name"]
            position = standing["position"]
            points = standing["points"]
            table_string += f"{position}. {team_name} - {points} points\n"


        await event.edit(f"📊 {league_name} Table:\n\n{table_string}", buttons=[[Button.inline("⬅️ Back", data=f"League:{league_code}")]])
    else:
        await event.edit("❌ Could not retrieve table data.", buttons=[[Button.inline("⬅️ Back", data=f"League:{league_code}")]])


@client.Callback(data=r"Fixtures\:(.*)")
async def league_fixtures(event):
    league_code = event.data_match.group(1).decode('utf-8')
    league_name = next(name for name, info in LEAGUES.items() if info["code"] == league_code)
    # Fetch next 10 matches
    data = fetch_data(f"competitions/{league_code}/matches", params={"dateFrom": "2024-01-01",  "dateTo": "2025-12-31"}) #Use wider date range for testing

    if data and data.get("matches"):

        fixture_string = ""
        for match in data["matches"][:10]:  # Display only the next 10 matches
            home_team = match["homeTeam"]["name"]
            away_team = match["awayTeam"]["name"]
            utc_date = match["utcDate"]
            fixture_string += f"{home_team} vs {away_team} - {utc_date}\n" #Format the date better

        await event.edit(f"📅 {league_name} Fixtures (Next 10):\n\n{fixture_string}", buttons=[[Button.inline("⬅️ Back", data=f"League:{league_code}")]])
    else:
        await event.edit("❌ Could not retrieve fixtures data.", buttons=[[Button.inline("⬅️ Back", data=f"League:{league_code}")]])



@client.Callback(data=r"Live\:(.*)")
async def live_scores(event):
    league_code = event.data_match.group(1).decode('utf-8')
    league_name = next(name for name, info in LEAGUES.items() if info["code"] == league_code)

    data = fetch_data("matches", params={"competitions": league_code, "status": "LIVE"})  # Corrected endpoint and parameter


    if data and data.get("matches"):
        live_scores_string = ""
        for match in data["matches"]:
            home_team = match["homeTeam"]["name"]
            away_team = match["awayTeam"]["name"]
            score_home = match["score"]["fullTime"]["home"]
            score_away = match["score"]["fullTime"]["away"]
            live_scores_string += f"{home_team} {score_home} - {score_away} {away_team}\n"

        await event.edit(f"🔴 {league_name} Live Scores:\n\n{live_scores_string}", buttons=[[Button.inline("⬅️ Back", data=f"League:{league_code}")]])
    else:
        await event.edit("❌ No live matches currently.", buttons=[[Button.inline("⬅️ Back", data=f"League:{league_code}")]])



@client.Callback(data=r"Scorers\:(.*)")
async def top_scorers(event):
    league_code = event.data_match.group(1).decode('utf-8')
    league_name = next(name for name, info in LEAGUES.items() if info["code"] == league_code)
    data = fetch_data(f"competitions/{league_code}/scorers") #Corrected Endpoint

    if data and data.get("scorers"):
        top_scorers_string = ""
        for scorer in data["scorers"][:10]:
            player_name = scorer["player"]["name"]
            team_name = scorer["team"]["name"]
            goals = scorer["goals"]
            top_scorers_string += f"{player_name} ({team_name}): {goals} goals\n"

        await event.edit(f"⚽ {league_name} Top Scorers:\n\n{top_scorers_string}", buttons=[[Button.inline("⬅️ Back", data=f"League:{league_code}")]])
    else:
        await event.edit("❌ Could not retrieve top scorers.", buttons=[[Button.inline("⬅️ Back", data=f"League:{league_code}")]])

@client.Callback(data="BackToLeagues")
async def back_to_leagues(event):
    await leagues_panel(event)

@client.Callback(data="ClosePanel")
async def close_panel(event):
    await event.edit("❌ Panel closed.")
