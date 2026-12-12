import asyncio
import requests
from urllib.parse import quote
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Weather"
__INFO__ = {"Help": "Show current weather and a three-day forecast for a city.", "Help_fa": "نمایش وضعیت فعلی هوا و پیش‌بینی سه‌روزه شهر.", "Commands": {"{CMD}SWeather <Country/City>": {"Help": "Get current conditions and forecast.", "Help_fa": "دریافت وضعیت فعلی و پیش‌بینی هوا."}}}
client.HELP.update({__NAME__: __INFO__})

def _fetch(city):
    response = requests.get("https://wttr.in/" + quote(city) + "?format=j1", headers={"User-Agent": "TNTSelf/1.15"}, timeout=(8, 20))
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
        fa = get_language("self", account_db=event.client.DB, global_db=client.DB) == "fa"
        lines = [f"🌤 **آب‌وهوای {data['name']}**" if fa else f"🌤 **WEATHER · {data['name']}**", "",
                 f"🌡 دما: {data['temp']}°C · احساس: {data['feels']}°C" if fa else f"🌡 Temperature: {data['temp']}°C · Feels like: {data['feels']}°C",
                 f"☁️ وضعیت: {data['desc']}" if fa else f"☁️ Conditions: {data['desc']}",
                 f"💧 رطوبت: {data['humidity']}% · باد: {data['wind']} km/h" if fa else f"💧 Humidity: {data['humidity']}% · Wind: {data['wind']} km/h",
                 "", "📅 **پیش‌بینی سه‌روزه**" if fa else "📅 **3-DAY FORECAST**"]
        for date, high, low, desc in data["days"]: lines.append(f"• {date}: ↑{high}° ↓{low}° · {desc}")
        await event.edit("\n".join(lines))
    except Exception as exc:
        fa = get_language("self", account_db=event.client.DB, global_db=client.DB) == "fa"
        await event.edit(("❌ شهر پیدا نشد یا سرویس هواشناسی در دسترس نیست: " if fa else "❌ City not found or weather service unavailable: ") + str(exc)[:150])
