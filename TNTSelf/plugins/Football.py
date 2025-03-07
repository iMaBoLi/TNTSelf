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

API_KEY = "961e1b29aa7d40fdbf4aac14a291ef3b"

BASE_URL = "https://api.football-data.org/v4"

LEAGUES = {
    "Premier League": {"code": "PL", "name": "Premier League"},
    "La Liga": {"code": "PD", "name": "La Liga"},
    "Serie A": {"code": "SA", "name": "Serie A"},
    "Bundesliga": {"code": "BL1", "name": "Bundesliga"},
    "Ligue 1": {"code": "FL1", "name": "Ligue 1"},
    "Champions League": {"code": "CL", "name": "Champions League"},
    "Iran Pro League": {"code": "IRN", "name": "Iran Pro League"},
    "Saudi Pro League": {"code": "KSA", "name": "Saudi Pro League"},
    "AFC Champions League": {"code": "AFCCL", "name": "AFC Champions League"},
    "Primeira Liga": {"code": "PT", "name": "Primeira Liga"},
    "UAE Pro League": {"code": "UAE", "name": "UAE Pro League"},
    "Brasileirão": {"code": "BRA", "name": "Brasileirão"}
}

TEXTS = {
    "wait": "Please wait...",
    "close_panel": "❌ Panel closed.",
    "select_league": "⚽ Select a league to view its details:",
    "back_to_leagues": "⬅️ Back to Leagues",
    "live_scores_no_matches": "❌ No live matches currently.",
    "table_error": "❌ Could not retrieve table data.",
    "fixtures_error": "❌ Could not retrieve fixtures data.",
    "scorers_error": "❌ Could not retrieve top scorers.",
    "live_scores_title": "🔴 {league_name} Live Scores:",
    "table_title": "📊 {league_name} Table:",
    "fixtures_title": "📅 {league_name} Fixtures (Next 10):",
    "top_scorers_title": "⚽ {league_name} Top Scorers:"
}

def fetch_data(endpoint, params=None):
    headers = {"X-Auth-Token": API_KEY}
    response = requests.get(f"{BASE_URL}/{endpoint}", headers=headers, params=params)
    if response.status_code == 200:
        return response.json()
    else:
        print(f"API Error: {response.status_code} - {response.text}")
        return None

@client.Command(command="Leagues")
async def getleagues(event):
    await event.edit(TEXTS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "FootballLeagues")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="FootballLeagues")
async def leagues_panel(event):
    text = TEXTS["select_league"]
    buttons = [
        [Button.inline(name, data=f"League:{info['code']}")] for name, info in LEAGUES.items()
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
        [Button.inline(TEXTS["back_to_leagues"], data="BackToLeagues")]
    ]

    await event.edit(f"⚽ {league_name} - Select an option:", buttons=buttons)

@client.Callback(data=r"Table\:(.*)")
async def league_table(event):
    league_code = event.data_match.group(1).decode('utf-8')
    league_name = next(name for name, info in LEAGUES.items() if info["code"] == league_code)
    data = fetch_data(f"competitions/{league_code}/standings")

    if data and data.get("standings"):
        table_string = "📊 " + league_name + " Table:\n\n"
        table_string += "Pos  | Team             | Points\n"
        table_string += "-----------------------------\n"  # Create the line separating header and rows

        for standing in data["standings"][0]["table"]:
            team_name = standing["team"]["shortName"]  # Use shortName for the team
            position = standing["position"]
            points = standing["points"]

            # Create a formatted row with team names and points aligned
            table_string += f"{position:<4} | {team_name:<15} | {points:<6}\n"
        
        table_string += "\n"  # Add extra line at the bottom for spacing
        await event.edit(table_string, buttons=[[Button.inline("⬅️ Back", data=f"League:{league_code}")]])
    else:
        await event.edit("❌ Could not retrieve table data.", buttons=[[Button.inline("⬅️ Back", data=f"League:{league_code}")]])
        
@client.Callback(data=r"Fixtures\:(.*)")
async def league_fixtures(event):
    league_code = event.data_match.group(1).decode('utf-8')
    league_name = next(name for name, info in LEAGUES.items() if info["code"] == league_code)
    data = fetch_data(f"competitions/{league_code}/matches")

    if data and data.get("matches"):
        fixture_string = ""
        for match in data["matches"][:10]:  # Display only the next 10 matches
            home_team = match["homeTeam"]["name"]
            away_team = match["awayTeam"]["name"]
            utc_date = match["utcDate"]
            fixture_string += f"{home_team} vs {away_team} - {utc_date}\n"

        await event.edit(f"{TEXTS['fixtures_title'].format(league_name=league_name)}\n\n{fixture_string}", buttons=[[Button.inline(TEXTS["back_to_leagues"], data=f"League:{league_code}")]])
    else:
        await event.edit(TEXTS["fixtures_error"], buttons=[[Button.inline(TEXTS["back_to_leagues"], data=f"League:{league_code}")]])

@client.Callback(data=r"Live\:(.*)")
async def live_scores(event):
    league_code = event.data_match.group(1).decode('utf-8')
    league_name = next(name for name, info in LEAGUES.items() if info["code"] == league_code)

    data = fetch_data("matches", params={"competitions": league_code, "status": "LIVE"})

    if data and data.get("matches"):
        live_scores_string = ""
        for match in data["matches"]:
            home_team = match["homeTeam"]["name"]
            away_team = match["awayTeam"]["name"]
            score_home = match["score"]["fullTime"]["home"]
            score_away = match["score"]["fullTime"]["away"]
            live_scores_string += f"{home_team} {score_home} - {score_away} {away_team}\n"

        await event.edit(f"{TEXTS['live_scores_title'].format(league_name=league_name)}\n\n{live_scores_string}", buttons=[[Button.inline(TEXTS["back_to_leagues"], data=f"League:{league_code}")]])
    else:
        await event.edit(TEXTS["live_scores_no_matches"], buttons=[[Button.inline(TEXTS["back_to_leagues"], data=f"League:{league_code}")]])

@client.Callback(data=r"Scorers\:(.*)")
async def top_scorers(event):
    league_code = event.data_match.group(1).decode('utf-8')
    league_name = next(name for name, info in LEAGUES.items() if info["code"] == league_code)
    data = fetch_data(f"competitions/{league_code}/scorers")

    if data and data.get("scorers"):
        top_scorers_string = ""
        for scorer in data["scorers"][:10]:
            player_name = scorer["player"]["name"]
            team_name = scorer["team"]["name"]
            goals = scorer["goals"]
            top_scorers_string += f"{player_name} ({team_name}): {goals} goals\n"

        await event.edit(f"{TEXTS['top_scorers_title'].format(league_name=league_name)}\n\n{top_scorers_string}", buttons=[[Button.inline(TEXTS["back_to_leagues"], data=f"League:{league_code}")]])
    else:
        await event.edit(TEXTS["scorers_error"], buttons=[[Button.inline(TEXTS["back_to_leagues"], data=f"League:{league_code}")]])

@client.Callback(data="BackToLeagues")
async def back_to_leagues(event):
    text = TEXTS["select_league"]
    buttons = [
        [Button.inline(name, data=f"League:{info['code']}")] for name, info in LEAGUES.items()
    ]
    buttons.append([Button.inline("Close", data="ClosePanel")])
    await event.edit(text=text, buttons=buttons)

@client.Callback(data="ClosePanel")
async def close_panel(event):
    await event.edit(TEXTS["close_panel"])