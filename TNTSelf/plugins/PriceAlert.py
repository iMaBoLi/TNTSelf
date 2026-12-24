"""A message when gold, coins, currencies or crypto reach the price you chose."""
import asyncio
import re
import time

from TNTSelf import client
from TNTSelf.functions.markets import fetch_crypto, fetch_market_data

__NAME__ = "Price Alert"
client.HELP.update({__NAME__: {
    "Help": "Get Told When Dollar, Gold, Coins Or Crypto Reach Your Price.",
    "Commands": {
        "{CMD}Alert <Asset> [> Or <] <Price>": {
            "Help": "To Add An Alert (Toman; Add $ For A Dollar Price Of A Crypto).",
            "Note": "Examples: Alert Dollar 120000, Alert Gold > 15m, Alert Btc < 60000$, Alert Eth 5%"},
        "{CMD}Alerts": {"Help": "To See Your Alerts And The Current Prices."},
        "{CMD}AlertDel <Number/All>": {"Help": "To Delete An Alert."},
        "{CMD}AlertRepeat <Number> <On/Off>": {"Help": "Alert Again Each Time The Price Returns To The Target."},
        "{CMD}AlertPrice <Asset>": {"Help": "The Current Price Of An Asset."},
        "{CMD}AlertAssets": {"Help": "The List Of Asset Names."},
        "{CMD}AlertDest <Bot/Saved/Here>": {"Help": "Where The Alerts Are Sent."},
        "{CMD}AlertReport <Hours/Off>": {"Help": "A Price Report Of Your Alert Assets Every Few Hours."},
    },
}})

KEY = "PRICE_ALERTS"
MAX_ALERTS = 30
# name: (market slug, label, priced in dollars)
ASSETS = {
    "dollar": ("dollar_rl", "US Dollar", False), "euro": ("eur", "Euro", False), "pound": ("gbp", "Pound", False),
    "dirham": ("aed", "Dirham", False), "lira": ("try", "Lira", False),
    "gold": ("geram18", "18K Gold", False), "gold24": ("geram24", "24K Gold", False),
    "mesghal": ("mesghal", "Mesghal", False), "silver": ("silver_999", "Silver 999", False),
    "emami": ("retail_sekee", "Emami Coin", False), "bahar": ("retail_sekeb", "Bahar Azadi Coin", False),
    "nim": ("retail_nim", "Half Coin", False), "rob": ("retail_rob", "Quarter Coin", False),
    "ounce": ("ons", "Gold Ounce", True),
}
CRYPTOS = ["btc", "eth", "ton", "trx", "bnb", "doge", "not", "shib", "sol", "xrp", "ada", "ltc"]
FARSI = {"دلار": "dollar", "یورو": "euro", "طلا": "gold", "سکه": "emami", "پوند": "pound", "درهم": "dirham",
         "لیر": "lira", "انس": "ounce", "بیتکوین": "btc", "تتر": "usdt"}
CRYPTOS.append("usdt")


def load(app):
    return {"items": [], "dest": "Bot", "report": 0, "reported": 0, **(app.DB.get_key(KEY) or {})}


def save(app, data):
    app.DB.set_key(KEY, data)


def asset_of(name):
    name = name.lower()
    name = FARSI.get(name, name)
    return name if name in ASSETS or name in CRYPTOS else None


def label(asset):
    return ASSETS[asset][1] if asset in ASSETS else asset.upper()


async def prices(wanted):
    """{(asset, unit): value} for the assets; unit is "T" (toman) or "$"."""
    out = {}
    market = [a for a in wanted if a in ASSETS]
    crypto = [a for a in wanted if a in CRYPTOS]
    if market:
        try:
            data = await asyncio.to_thread(fetch_market_data)
            for asset in market:
                slug, _, dollars = ASSETS[asset]
                if slug in data:
                    out[(asset, "$" if dollars else "T")] = data[slug]["price"] if dollars else data[slug]["price"] / 10
        except Exception as exc:
            client.LOGS.warning("Price alert market fetch failed: %s", exc)
    if crypto:
        try:
            data = await asyncio.to_thread(fetch_crypto, crypto)
            for asset in crypto:
                info = data.get(asset) or {}
                if info.get("rial"):
                    out[(asset, "T")] = info["rial"] / 10
                if info.get("usd"):
                    out[(asset, "$")] = info["usd"]
        except Exception as exc:
            client.LOGS.warning("Price alert crypto fetch failed: %s", exc)
    return out


def money(value, unit):
    if value is None:
        return "-"
    number = f"{value:,.0f}" if value >= 1000 else f"{value:,.6f}".rstrip("0").rstrip(".")
    return f"{number}$" if unit == "$" else f"{number} T"


def reached(item, price):
    if item["op"] == "%":
        return abs(price - item["base"]) / item["base"] * 100 >= item["value"]
    return price >= item["value"] if item["op"] == ">" else price <= item["value"]


def describe(item):
    target = f"± {item['value']:g}%" if item["op"] == "%" else f"{item['op']} {money(item['value'], item['unit'])}"
    return f"{label(item['asset'])} {target}"


async def notify(app, dest, text):
    if dest == "Bot":
        try:
            return await client.bot.send_message(app.me.id, text)
        except Exception as exc:
            client.LOGS.warning("Price alert through the bot failed: %s", exc)
    await app.send_message("me" if dest in ("Bot", "Saved") else dest, text)


async def check_alerts():
    apps = [(app, load(app)) for app in list(client.clients.values())]
    now = time.time()
    due = {app.me.id: bool(d["report"] and now - d["reported"] >= d["report"] * 3600) for app, d in apps}
    wanted = {item["asset"] for app, d in apps for item in d["items"] if item["armed"] or item["repeat"]}
    wanted |= {item["asset"] for app, d in apps if due[app.me.id] for item in d["items"]}
    if not wanted:
        return
    current = await prices(wanted)
    for app, _ in apps:
        try:
            data = load(app)
            messages, changed, keep = [], False, []
            for item in data["items"]:
                price = current.get((item["asset"], item["unit"]))
                remove = False
                if price is not None:
                    hit = reached(item, price)
                    if hit and item["armed"]:
                        messages.append(f"**֍ Price Alert!** 🔔\n\n**֍ {describe(item)}**\n"
                                        f"**֍ Now:** `{money(price, item['unit'])}`")
                        changed = True
                        remove = not item["repeat"]
                        item["armed"] = False
                        if item["op"] == "%":  # measure the next move from here
                            item["base"], item["armed"] = price, True
                    elif not hit and not item["armed"]:
                        item["armed"] = changed = True
                if not remove:
                    keep.append(item)
            data["items"] = keep
            if due[app.me.id] and data["items"]:
                pairs = dict.fromkeys((i["asset"], i["unit"]) for i in data["items"])
                lines = [f"**֍ {label(a)}:** `{money(current.get((a, u)), u)}`" for a, u in pairs]
                messages.append("**֍ Price Report**\n\n" + "\n".join(lines))
                data["reported"], changed = now, True
            if changed:
                save(app, data)
            for text in messages:
                await notify(app, data["dest"], text)
        except Exception:
            client.LOGS.exception("Price alert job failed")


client.scheduler.add_job(check_alerts, "interval", seconds=60, id="price_alerts", replace_existing=True)


def number_of(text):
    text = text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")).replace(",", "").lower()
    factor = {"k": 1e3, "m": 1e6, "b": 1e9}.get(text[-1:], 1)
    return float(text[:-1] if factor > 1 else text) * factor


@client.Command(command=r"Alert\s+(\S+)\s*([<>])?\s*([\d۰-۹.,]+[kKmMbB]?)\s*([$%])?")
async def alert_add(event):
    name, op, raw, sign = event.pattern_match.groups()
    asset = asset_of(name)
    if not asset:
        return await event.edit(f"**֍ Unknown Asset. See** `{client.CMD}AlertAssets`")
    try:
        value = number_of(raw)
    except ValueError:
        value = 0
    if value <= 0:
        return await event.edit("**֍ The Price Is Not Valid.**")
    dollars = ASSETS[asset][2] if asset in ASSETS else sign == "$"
    unit = "$" if dollars else "T"
    price = (await prices({asset})).get((asset, unit))
    if price is None:
        return await event.edit("**֍ The Current Price Is Not Available. Try Again Shortly.**")
    data = load(event.client)
    if len(data["items"]) >= MAX_ALERTS:
        return await event.edit(f"**֍ You Can Have Up To** `{MAX_ALERTS}` **Alerts.**")
    op = "%" if sign == "%" else op or (">" if value > price else "<")
    item = {"asset": asset, "unit": unit, "op": op, "value": value, "base": price, "armed": True, "repeat": op == "%"}
    data["items"].append(item)
    save(event.client, data)
    await event.edit(f"**֍ Alert** `#{len(data['items'])}` **Added:** `{describe(item)}`\n\n"
                     f"**֍ Now:** `{money(price, unit)}`")


@client.Command(command="Alerts")
async def alert_list(event):
    data = load(event.client)
    if not data["items"]:
        return await event.edit("**֍ There Is No Price Alert.**")
    current = await prices({item["asset"] for item in data["items"]})
    lines = ["**֍ Price Alerts**", ""]
    for number, item in enumerate(data["items"], 1):
        repeat = " 🔁" if item["repeat"] else ""
        lines.append(f"`#{number}` **{describe(item)}**{repeat}\n▪️ **Now:** "
                     f"`{money(current.get((item['asset'], item['unit'])), item['unit'])}`")
    lines += ["", f"**֍ Sent To:** `{data['dest']}`",
              f"**֍ Report:** `{'Every ' + str(data['report']) + 'h' if data['report'] else 'Off'}`"]
    await event.edit("\n".join(lines))


@client.Command(command=r"AlertDel\s+(\d+|All)")
async def alert_del(event):
    data, target = load(event.client), event.pattern_match.group(1)
    if target.lower() == "all":
        data["items"] = []
    elif 1 <= int(target) <= len(data["items"]):
        data["items"].pop(int(target) - 1)
    else:
        return await event.edit("**֍ The Alert Was Not Found.**")
    save(event.client, data)
    await event.edit("**֍ Done.**")


@client.Command(command=r"AlertRepeat\s+(\d+)\s+(On|Off)")
async def alert_repeat(event):
    data = load(event.client)
    number, value = int(event.pattern_match.group(1)), event.pattern_match.group(2).lower() == "on"
    if not 1 <= number <= len(data["items"]):
        return await event.edit("**֍ The Alert Was Not Found.**")
    data["items"][number - 1]["repeat"] = value
    save(event.client, data)
    await event.edit(f"**֍ Alert** `#{number}` **Repeat:** `{'On' if value else 'Off'}`")


@client.Command(command=r"AlertPrice\s+(\S+)")
async def alert_price(event):
    asset = asset_of(event.pattern_match.group(1))
    if not asset:
        return await event.edit(f"**֍ Unknown Asset. See** `{client.CMD}AlertAssets`")
    current = await prices({asset})
    lines = [f"**֍ {label(asset)}**", ""] + [f"**֍ Price:** `{money(v, unit)}`" for (_, unit), v in current.items()]
    await event.edit("\n".join(lines) if current else "**֍ The Price Is Not Available. Try Again Shortly.**")


@client.Command(command="AlertAssets")
async def alert_assets(event):
    lines = ["**֍ Assets**", ""] + [f"▪️ `{name}` : {value[1]}" for name, value in ASSETS.items()]
    lines += ["", "**֍ Crypto:** " + ", ".join(f"`{name}`" for name in CRYPTOS)]
    await event.edit("\n".join(lines))


@client.Command(command=r"AlertDest\s+(Bot|Saved|Here)")
async def alert_dest(event):
    data = load(event.client)
    value = event.pattern_match.group(1).title()
    data["dest"] = event.chat_id if value == "Here" else value
    save(event.client, data)
    await event.edit(f"**֍ Alerts Are Sent To** `{value}`")


@client.Command(command=r"AlertReport\s+(\d+|Off)")
async def alert_report(event):
    data = load(event.client)
    raw = event.pattern_match.group(1)
    data["report"], data["reported"] = (min(int(raw), 168) if raw.isdigit() else 0), 0
    save(event.client, data)
    await event.edit(f"**֍ Price Report:** `{'Every ' + str(data['report']) + 'h' if data['report'] else 'Off'}`")
