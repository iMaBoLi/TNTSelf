from TNTSelf import client
import os
import random
import re
import secrets

__NAME__ = "Unsplash"
__INFO__ = {
    "Help": "Search And Download Images From Unsplash!",
    "Commands": {
        "{CMD}SetUnsplashKey <Key>": {
            "Help": "To Set Unsplash API Key",
            "Input": {"<Key>": "Unsplash API Key"}
        },
        "{CMD}SUnsplash <query>": {
            "Help": "To Search And Download Images From Unsplash",
            "Input": {"<query>": "Search Keywords"},
            "Note": "Options Can Be Added To The Query: `count:5` (1-10), `orient:landscape|portrait|squarish`, `color:red` (Black_and_white, Black, White, Yellow, Orange, Red, Purple, Magenta, Green, Teal, Blue)."
        },
        "{CMD}SUnsplashPng <query>": {
            "Help": "To Get The Images As Files (No Compression)",
            "Input": {"<query>": "Search Keywords"}
        },
        "{CMD}RUnsplash <query>": {
            "Help": "To Get One Random Photo (Query Is Optional)",
            "Input": {"<query>": "Optional Keywords"}
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "setapi": "**{STR} The Unsplash API Key Has Been Saved!**",
    "notsave": "**{STR} The Unsplash API Key Is Not Saved!** Use `.SetUnsplashKey <Key>`",
    "notfound": "**{STR} No Images Found For Your Query!**",
    "error": "**{STR} An Error Occurred During The Search!**\n\n**{STR} Error:** ( `{}` )",
    "downloading": "**{STR} Downloading Images For Query** ( `{}` )\n\n`{STR} Please Wait . . .`",
    "completed": "**{STR} Images For Query** ( `{}` ) **Downloaded And Sent Successfully!**",
    "credit": "**{STR} Photo By** [{}]({}) **On Unsplash**",
    "ratelimit": "**֍ Rate Limit Reached (Demo Keys Allow 50 Requests Per Hour)**",
}

API = "https://api.unsplash.com"
ORIENTS = {"landscape", "portrait", "squarish"}
COLORS = {"black_and_white", "black", "white", "yellow", "orange", "red", "purple", "magenta", "green", "teal", "blue"}


def parse_query(text):
    """Split `cats count:3 color:red` into (query, options)."""
    options = {}

    def grab(match):
        key, value = match.group(1).lower(), match.group(2).lower()
        if key == "count" and value.isdigit():
            options["count"] = max(1, min(int(value), 10))
        elif key in ("orient", "orientation") and value in ORIENTS:
            options["orientation"] = value
        elif key == "color" and value in COLORS:
            options["color"] = value
        return ""

    query = re.sub(r"\b(count|orient|orientation|color):(\S+)", grab, text)
    return " ".join(query.split())[:70], options


async def api_get(path, api_key, params):
    from aiohttp import ClientSession, ClientTimeout
    params = {**params, "client_id": api_key}
    async with ClientSession(timeout=ClientTimeout(total=30)) as session:
        async with session.get(API + path, params=params) as response:
            if response.status == 403 and "Rate Limit" in await response.text():
                return False, client.getstrings(STRINGS)["ratelimit"]
            try:
                data = await response.json(content_type=None)
            except Exception:
                data = {}
            if response.status != 200:
                errs = data.get("errors") if isinstance(data, dict) else None
                return False, errs[0] if errs else f"HTTP Error {response.status}"
            return True, data


def photo_info(item):
    user = item.get("user", {})
    link = user.get("links", {}).get("html", "https://unsplash.com")
    return {"url": item["urls"]["raw"], "name": user.get("name", "Unknown"), "link": link}


async def unsplash_search(event, query, options=None):
    options = options or {}
    api_key = event.client.DB.get_key("UNSPLASH_APIKEY")
    if not api_key:
        return False, "Unsplash API Key Not Found"
    params = {"query": query, "per_page": 30, "order_by": "relevant", "content_filter": "high"}
    for key in ("orientation", "color"):
        if key in options:
            params[key] = options[key]
    status, data = await api_get("/search/photos", api_key, params)
    if not status:
        return False, data
    results = data.get("results", [])
    if not results:
        return False, "No Images Found"
    random.shuffle(results)
    return True, [photo_info(item) for item in results[:options.get("count", 10)]]


async def random_photo(event, query, options):
    api_key = event.client.DB.get_key("UNSPLASH_APIKEY")
    if not api_key:
        return False, "Unsplash API Key Not Found"
    params = {"content_filter": "high"}
    if query:
        params["query"] = query
    for key in ("orientation", "color"):
        if key in options:
            params[key] = options[key]
    status, data = await api_get("/photos/random", api_key, params)
    if not status:
        return False, data
    return True, [photo_info(data)]


@client.Command(command="SetUnsplashKey (.*)")
async def save_unsplash_api(event):
    await event.edit(client.STRINGS["wait"])
    event.client.DB.set_key("UNSPLASH_APIKEY", event.pattern_match.group(1).strip())
    await event.edit(client.getstrings(STRINGS)["setapi"])


async def send_photos(event, result, label, as_file):
    photos = []
    try:
        token = secrets.token_hex(3)
        for index, info in enumerate(result):
            path = os.path.join(event.client.PATH, f"UnsImage_{token}_{index + 1}.jpg")
            photos.append(await client.functions.download_file(info["url"] + ("&" if "?" in info["url"] else "?") + "w=2400&fm=jpg&q=90", path))
        captions = [client.getstrings(STRINGS)["credit"].format(info["name"], info["link"]) for info in result]
        if len(photos) == 1:
            await event.client.send_file(event.chat_id, photos[0], caption=captions[0], force_document=as_file)
        else:
            await event.client.send_file(event.chat_id, photos, caption=captions, force_document=as_file)
        await event.delete()
    except Exception as error:
        await event.edit(client.getstrings(STRINGS)["error"].format(str(error)[:100] or type(error).__name__))
    finally:
        for file in photos:
            if file and os.path.exists(file):
                os.remove(file)


@client.Command(command="SUnsplash(Png | )(.*)", limitCmd=60)
async def unsplash_search_cmd(event):
    await event.edit(client.STRINGS["wait"])
    sendtype = event.pattern_match.group(1)
    query, options = parse_query(event.pattern_match.group(2))
    if not event.client.DB.get_key("UNSPLASH_APIKEY"):
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    if not query:
        return await event.edit(client.getstrings(STRINGS)["notfound"])
    await event.edit(client.getstrings(STRINGS)["downloading"].format(query))
    status, result = await unsplash_search(event, query, options)
    if not status:
        return await event.edit(client.getstrings(STRINGS)["error"].format(result))
    await send_photos(event, result, query, "Png" in sendtype.title())


@client.Command(command="RUnsplash ?(.*)", limitCmd=60)
async def unsplash_random_cmd(event):
    await event.edit(client.STRINGS["wait"])
    if not event.client.DB.get_key("UNSPLASH_APIKEY"):
        return await event.edit(client.getstrings(STRINGS)["notsave"])
    query, options = parse_query(event.pattern_match.group(1))
    status, result = await random_photo(event, query, options)
    if not status:
        return await event.edit(client.getstrings(STRINGS)["error"].format(result))
    await send_photos(event, result, query or "random", False)
