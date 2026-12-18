import json
import re
import time

from TNTSelf import client

__NAME__ = "Car Price"
__INFO__ = {
    "Help": "To Search Iranian Car Market Prices And See The Prices Of Popular Cars!",
    "Commands": {
        "{CMD}CarPrice": {
            "Help": "To Show The Market Prices Of The Most Popular Iranian Cars"
        },
        "{CMD}CarPrice <Search>": {
            "Help": "To Search The Market Price Of A Car By Brand, Model Or Trim",
            "Input": {
                "<Search>": "Brand, Model Or Trim Words ( Like: پژو 207 اتوماتیک , تارا , سایپا )"
            },
            "Note": "Prices are in Toman and come from the Hamrah Mechanic market list. The result is cached for 15 minutes."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "popular": "**{STR} Popular Iranian Cars Market Prices**\n\n{}\n\n**{STR} Updated:** ( `{}` )",
    "result": "**{STR} Car Price Search:** ( `{}` )\n\n{}\n\n**{STR} Found:** ( `{}` )",
    "notfound": "**{STR} No Car Was Found For This Search!**",
    "failed": "**{STR} Could Not Get The Car Prices:** `{}`",
}

URL = "https://www.hamrah-mechanic.com/carprice/"
HEADERS = {"User-Agent": "Mozilla/5.0"}
CACHE = {"time": 0, "cars": [], "updated": ""}
IRAN_BRANDS = ("ایران خودرو", "سایپا", "پارس خودرو", "مدیران خودرو", "گروه بهمن", "کرمان موتور")
POPULAR = ["پژو 206", "پژو 207", "پژو پارس", "سمند", "دنا", "رانا", "تارا", "پراید", "ساینا", "کوییک", "شاهین",
           "اطلس", "تیبا", "ساینا", "آریو", "هایما", "فیدلیتی", "دیگنیتی"]
LIMIT = 4000


def norm(text):
    text = str(text).replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ").lower()
    text = text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    return re.sub(r"\s+", " ", text).strip()


def toman(value):
    value = int(value)
    if value >= 1_000_000_000:
        return f"{value / 1_000_000_000:.2f}".rstrip("0").rstrip(".") + " B"
    return f"{value / 1_000_000:.0f} M"


async def load():
    if CACHE["cars"] and time.time() - CACHE["time"] < 900:
        return CACHE["cars"]
    html = await client.functions.request(URL, headers=HEADERS)
    match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    data = json.loads(match.group(1))["props"]["pageProps"]["brandPricesList"]
    cars = []
    for brand in data:
        for car in brand.get("carPriceOnBrandDetails", []):
            if car.get("marketPrice"):
                cars.append(car)
    CACHE.update(time=time.time(), cars=cars, updated=str(data[0].get("lastUpdateTime", ""))[:16].replace("T", " ") if data else "")
    return cars


def popular_lines(cars):
    lines = []
    for name in dict.fromkeys(POPULAR):
        key = norm(name)
        found = [c for c in cars if c["brandName"].strip() in IRAN_BRANDS and key in norm(c["modelName"])]
        if not found:
            continue
        year = max(c["carYear"] for c in found)
        prices = [c["marketPrice"] for c in found if c["carYear"] == year]
        low, high = min(prices), max(prices)
        value = toman(low) if low == high else f"{toman(low)} - {toman(high)}"
        lines.append(f"**{{STR}} {found[0]['modelName'].strip()}** ( `{year}` ): `{value}`")
    return lines


@client.Command(command="CarPrice ?(.*)?")
async def carprice(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    try:
        cars = await load()
    except Exception as exc:
        return await event.edit(strings["failed"].format(str(exc).replace("`", "'")[:150]))
    query = norm(event.pattern_match.group(1) or "")
    if not query:
        lines = popular_lines(cars)
        if not lines:
            return await event.edit(strings["notfound"])
        text = strings["popular"].format("\n".join(lines), CACHE["updated"])
        return await event.edit(text.replace("{STR}", client.STR))
    words = query.split()
    found = [c for c in cars if all(w in norm(f"{c['brandName']} {c['modelName']} {c['carTypeName']} {c['carYear']}") for w in words)]
    if not found:
        return await event.edit(strings["notfound"])
    found.sort(key=lambda c: (c["modelName"], -c["carYear"], c["marketPrice"]))
    lines, size = [], 0
    for car in found:
        line = f"**{{STR}} {car['modelName'].strip()}** {car['carTypeName'].strip()} ( `{car['carYear']}` ): `{toman(car['marketPrice'])}`".replace("{STR}", client.STR)
        if size + len(line) > LIMIT - 300 or len(lines) >= 30:
            lines.append("...")
            break
        lines.append(line)
        size += len(line) + 1
    await event.edit(strings["result"].format(query, "\n".join(lines), len(found)))
