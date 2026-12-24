import asyncio
import math
import random
import re
import time
from urllib.parse import quote_plus

from pyrogram import raw

from TNTSelf import client

__NAME__ = "Fake Location"
__INFO__ = {
    "Help": "To Send A Moving Fake Live Location From A Start Point To A Destination!",
    "Commands": {
        "{CMD}sfakelocation <Chat> <From>-<To>": {
            "Help": "To Send A Live Location That Travels From The First Place To The Second Place Like A Real Trip",
            "Input": {
                "<Chat>": "Chat Id, Username Or Here For The Current Chat",
                "<From>-<To>": "Two City Names Or Two Coordinates ( Lat,Lon ) Separated By A Dash"
            },
            "Note": "Example: Sfakelocation @aroxselfsbot Tehran-parand Or Sfakelocation Here 35.69,51.39-35.52,51.02. The Route And The Speed Follow Real Roads When The Route Service Is Reachable."
        },
        "{CMD}stopfakelocation": {
            "Help": "To Stop All Of Your Running Fake Live Locations"
        },
        "{CMD}stopfakelocation <Chat>": {
            "Help": "To Stop The Fake Live Location Of One Chat",
            "Input": {
                "<Chat>": "Chat Id, Username Or Here"
            }
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "start": "**{STR} The Fake Live Location Has Started!**\n\n**{STR} From:** `{}`\n**{STR} To:** `{}`\n**{STR} Distance:** ( `{}` ) **Km**\n**{STR} Trip Time:** ( `{}` )",
    "arrived": "**{STR} The Fake Live Location Arrived At The Destination!**",
    "stopped": "**{STR} The Fake Live Locations Were Stopped:** ( `{}` )",
    "nostop": "**{STR} There Is No Running Fake Live Location!**",
    "badplace": "**{STR} Could Not Find This Place:** `{}`",
    "badchat": "**{STR} Could Not Find This Chat:** `{}`",
    "badformat": "**{STR} Write Two Places Separated By A Dash, Like:** `tehran-parand`",
    "failed": "**{STR} The Fake Location Failed:** `{}`",
}

HEADERS = {"User-Agent": "TNTSelf/1.0 (fake-location)"}
COORD = r"-?\d{1,3}(?:\.\d+)?\s*,\s*-?\d{1,3}(?:\.\d+)?"
STEP = 10
JOBS = {}


def haversine(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(h))


def bearing(a, b):
    lat1, lat2, dlon = math.radians(a[0]), math.radians(b[0]), math.radians(b[1] - a[1])
    y = math.sin(dlon) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(dlon)
    return int((math.degrees(math.atan2(y, x)) + 360) % 360) or 360


def split_places(text):
    both = re.fullmatch(rf"\s*({COORD})\s*-\s*({COORD})\s*", text)
    if both:
        return both.group(1), both.group(2)
    if "-" not in text:
        return None
    first, second = text.split("-", 1)
    if not first.strip() or not second.strip():
        return None
    return first.strip(), second.strip()


async def geocode(place):
    if re.fullmatch(COORD, place):
        lat, lon = (float(v) for v in place.replace(" ", "").split(","))
        return lat, lon
    url = f"https://nominatim.openstreetmap.org/search?format=json&limit=1&q={quote_plus(place)}"
    data = await client.functions.request(url, headers=HEADERS, re_json=True)
    if not data:
        return None
    return float(data[0]["lat"]), float(data[0]["lon"])


async def get_route(a, b):
    """Return (points[(lat, lon)], meters, seconds). Falls back to a straight line at 60 km/h."""
    try:
        url = (f"https://router.project-osrm.org/route/v1/driving/{a[1]},{a[0]};{b[1]},{b[0]}"
               "?overview=full&geometries=geojson")
        data = await client.functions.request(url, headers=HEADERS, re_json=True)
        route = data["routes"][0]
        points = [(lat, lon) for lon, lat in route["geometry"]["coordinates"]]
        if len(points) >= 2:
            return points, float(route["distance"]), float(route["duration"])
    except Exception:
        pass
    meters = haversine(a, b)
    return [a, b], meters, meters / (60 / 3.6)


def position(points, lengths, distance):
    """Point at a distance along the polyline and the bearing of its segment."""
    if distance >= lengths[-1]:
        return points[-1], bearing(points[-2], points[-1])
    low, high = 0, len(lengths) - 1
    while high - low > 1:
        mid = (low + high) // 2
        if lengths[mid] <= distance:
            low = mid
        else:
            high = mid
    span = lengths[high] - lengths[low] or 1
    ratio = (distance - lengths[low]) / span
    a, b = points[low], points[high]
    return (a[0] + (b[0] - a[0]) * ratio, a[1] + (b[1] - a[1]) * ratio), bearing(a, b)


def geo_media(point, heading, period=None, stopped=None):
    return raw.types.InputMediaGeoLive(
        geo_point=raw.types.InputGeoPoint(lat=point[0], long=point[1]),
        heading=heading, period=period, stopped=stopped)


def message_id(result):
    for update in getattr(result, "updates", []):
        message = getattr(update, "message", None)
        if message is not None and hasattr(message, "id"):
            return message.id
    raise RuntimeError("Live Location Message Was Not Created")


async def resolve_chat(app, value, here):
    value = value.strip()
    if value.lower() == "here":
        return here
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    return value.lstrip("@")


async def travel(app, key, peer, points, lengths, total, seconds, first):
    speed = total / max(seconds, 1)
    period = int(min(max(seconds + 300, 60), 86400))
    result = await app.invoke(raw.functions.messages.SendMedia(
        peer=peer, media=geo_media(points[0], bearing(points[0], points[1]), period=period),
        message="", random_id=random.getrandbits(63)))
    msg_id = message_id(result)
    started = time.time()
    last = points[0]
    try:
        while True:
            await asyncio.sleep(STEP)
            walked = min((time.time() - started) * speed, total)
            point, heading = position(points, lengths, walked)
            done = walked >= total
            await app.invoke(raw.functions.messages.EditMessage(
                peer=peer, id=msg_id, media=geo_media(point, heading, stopped=True if done else None)))
            last = point
            if done:
                break
    except asyncio.CancelledError:
        try:
            await app.invoke(raw.functions.messages.EditMessage(peer=peer, id=msg_id, media=geo_media(last, 1, stopped=True)))
        except Exception:
            pass
        raise
    finally:
        JOBS.pop(key, None)


@client.Command(command=r"sfakelocation (\S+) (.+)", userid=True)
async def sfakelocation(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    app = event.client
    chat = await resolve_chat(app, event.pattern_match.group(1), event.chat_id)
    places = split_places(event.pattern_match.group(2))
    if not places:
        return await event.edit(strings["badformat"])
    try:
        peer = await app.resolve_peer(chat)
    except Exception:
        return await event.edit(strings["badchat"].format(chat))
    try:
        a = await geocode(places[0])
        if not a:
            return await event.edit(strings["badplace"].format(places[0]))
        b = await geocode(places[1])
        if not b:
            return await event.edit(strings["badplace"].format(places[1]))
        points, total, seconds = await get_route(a, b)
        lengths = [0.0]
        for i in range(1, len(points)):
            lengths.append(lengths[-1] + haversine(points[i - 1], points[i]))
        total = lengths[-1] or 1
    except Exception as exc:
        return await event.edit(strings["failed"].format(str(exc).replace("`", "'")[:150]))
    key = (app.me.id, str(chat))
    if key in JOBS:
        JOBS[key].cancel()
    JOBS[key] = asyncio.create_task(travel(app, key, peer, points, lengths, total, seconds, a))
    hours, minutes = int(seconds // 3600), int(seconds % 3600 // 60)
    await event.edit(strings["start"].format(places[0], places[1], round(total / 1000, 1), f"{hours}h {minutes}m"))


@client.Command(command=r"stopfakelocation ?(\S*)", userid=True)
async def stopfakelocation(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    uid, value = event.client.me.id, event.pattern_match.group(1)
    if value:
        chat = await resolve_chat(event.client, value, event.chat_id)
        keys = [k for k in JOBS if k == (uid, str(chat))]
    else:
        keys = [k for k in JOBS if k[0] == uid]
    if not keys:
        return await event.edit(strings["nostop"])
    for key in keys:
        JOBS[key].cancel()
    await event.edit(strings["stopped"].format(len(keys)))
