from TNTSelf import client
import requests

__NAME__ = "Weather"
__INFO__ = {
    "Help": "To Get Weather Status In Country And Cities!",
    "Commands": {
        "{CMD}SWeather <Country/City>": {
            "Help": "To Get Weather Status",
            "Input": {
                "<Country/City>": "Country/City Name"
            }
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notcity": "**{STR} The City With Name** ( `{}` ) **Is Not Founded!**",
    "weather": "**{STR} City:** ( `{}` )\n**{STR} Location:** ( `{}` )\n\n**{STR} Temperature:** ( `{}` )\n**{STR} Max Temp:** ( `{}` )\n**{STR} Min Temp:** ( `{}` )\n**{STR} Status:** ( `{}` - `{}` )\n**{STR} Wind:** ( `{}` - `{}` )",
}

def get_weather(city):
    tresult = requests.get(f"https://wttr.in/{city}")
    if "404 UNKNOWN LOCATION" in tresult.text:
        return {}
    r = requests.get(f"https://wttr.in/{city}?format=j1").json()
    desc = r["current_condition"][0]["weatherDesc"][0]["value"]
    emoji_map = {
        "Sunny": "☀️", "Clear": "🌙", "Partly cloudy": "⛅", "Cloudy": "☁️",
        "Overcast": "☁️", "Mist": "🌫️", "Patchy rain possible": "🌦️",
        "Light rain": "🌧️", "Heavy rain": "🌧️", "Thunderstorm": "⛈️",
        "Snow": "❄️", "Fog": "🌁"
    }
    result = {
        "location": r.get("nearest_area", [{}])[0].get("areaName", [{}])[0].get("value", ""),
        "latitude": r.get("nearest_area", [{}])[0].get("latitude", ""),
        "longitude": r.get("nearest_area", [{}])[0].get("longitude", ""),
        "current_temp": f'{r["current_condition"][0]["temp_C"]}°C',
        "max_temp": f'{r["weather"][0]["maxtempC"]}°C',
        "min_temp": f'{r["weather"][0]["mintempC"]}°C',
        "weather_desc": desc,
        "weather_emoji": emoji_map.get(desc, "🌈"),
        "wind_speed_kph": f'{r["current_condition"][0]["windspeedKmph"]} km/h',
        "wind_dir": r["current_condition"][0]["winddir16Point"],
    }
    return result

@client.Command(command="SWeather (.*)")
async def getweatherstatus(event):
    await event.edit(client.STRINGS["wait"])
    city = event.pattern_match.group(1)
    result = get_weather(city)
    if not result:
        return await event.edit(client.getstrings(STRINGS)["notcity"].format(city))
    location = f'{result["longitude"]},{result["latitude"]}' if result["longitude"] and result["latitude"] else '-'
    text = client.getstrings(STRINGS)["weather"].format(result["location"], location, result["current_temp"], result["max_temp"], result["min_temp"], result["weather_desc"], result["weather_emoji"], result["wind_speed_kph"], result["wind_dir"])
    await event.edit(text=text)
