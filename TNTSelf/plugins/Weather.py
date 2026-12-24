import asyncio
import requests
from TNTSelf.functions import httpclient
from urllib.parse import quote
from TNTSelf import client
from TNTSelf.functions.strings import hbold

__NAME__ = "Weather"
__INFO__ = {"Help": "Show Current Weather And A Three-day Forecast For A City.", "Commands": {"{CMD}SWeather <Country/City>": {"Help": "Get Current Conditions And Forecast."}}}
client.HELP.update({__NAME__: __INFO__})

def _fetch(city):
    response = httpclient.cached_get("https://wttr.in/" + quote(city) + "?format=j1", ttl=300, headers={"User-Agent": "TNTSelf/1.15"}, timeout=(8, 20))
    response.raise_for_status()
    data = response.json()
    current = data["current_condition"][0]
    area = data.get("nearest_area", [{}])[0]
    name = area.get("areaName", [{}])[0].get("value", city)
    days = []
    for day in data.get("weather", [])[:3]:
        hourly = day.get("hourly") or [{}]
        desc = hourly[min(4, len(hourly)-1)].get("weatherDesc", [{}])[0].get("value", "—")
        days.append((day.get("date", ""), day.get("maxtempC", "?"), day.get("mintempC", "?"), desc))
    return {"name": name, "temp": current.get("temp_C"), "feels": current.get("FeelsLikeC"), "desc": current.get("weatherDesc", [{}])[0].get("value", "—"), "humidity": current.get("humidity"), "wind": current.get("windspeedKmph"), "days": days}

@client.Command(command=r"SWeather\s+(.+)", limitCmd=20)
async def weather(event):
    city = event.pattern_match.group(1).strip()
    await event.edit(client.STRINGS["wait"])
    try:
        data = await asyncio.to_thread(_fetch, city)
        lines = [f"🌤 WEATHER · {data['name']}", "",
                 f"🌡 Temperature: {data['temp']}°C · Feels Like: {data['feels']}°C",
                 f"☁️ Conditions: {data['desc']}",
                 f"💧 Humidity: {data['humidity']}% · Wind: {data['wind']} km/h",
                 "", "📅 3-DAY FORECAST"]
        for date, high, low, desc in data["days"]: lines.append(f"• {date}: ↑{high}° ↓{low}° · {desc}")
        await event.edit(hbold("\n".join(lines)), parse_mode="html")
    except Exception as exc:
        await event.edit(hbold("❌ City Not Found Or Weather Service Unavailable: " + str(exc)[:150]), parse_mode="html")
