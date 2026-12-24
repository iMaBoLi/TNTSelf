"""Mobile phone prices and specifications.

Sources: mobile.ir (specs, shop prices, photos) and Torob (market prices).
"""
import asyncio
import html
import os
import re
import secrets
import time

from TNTSelf import client
from TNTSelf.functions import httpclient

__NAME__ = "Mobile"
__INFO__ = {
    "Help": "Mobile Phone Prices, Full Specifications, Comparison, Photos And Price Alerts!",
    "Commands": {
        "{CMD}Phone <Name>": {
            "Help": "To Get Overview And Price Range Of A Phone",
            "Input": {"<Name>": "Model Name ( Like: Galaxy S24 )"},
        },
        "{CMD}PhoneSpecs <Name>": {"Help": "To Get The Full Specifications Of A Phone"},
        "{CMD}PhoneSpec <Name> / <Section>": {
            "Help": "To Get One Section Of The Specifications",
            "Input": {"<Section>": "Persian Section Name As Shown On Mobile.ir"},
        },
        "{CMD}PhoneSearch <Name>": {"Help": "To List The Models That Match A Name"},
        "{CMD}PhonePrice <Name>": {"Help": "To List Shop Prices Of A Phone ( Cheapest First )"},
        "{CMD}PhoneTorob <Name>": {"Help": "To See Torob Market Prices"},
        "{CMD}PhoneBudget <Max> or <Min-Max>": {
            "Help": "To Find Phones In A Price Range",
            "Input": {"<Max>": "Price In Million Toman ( Like: 30 Or 20-40 )"},
            "Note": "A Brand Can Be Added At The End: PhoneBudget 20-40 Samsung",
        },
        "{CMD}PhoneBrand <Brand>": {"Help": "To See The Latest Prices Of A Brand"},
        "{CMD}PhoneNew": {"Help": "To See The Latest Updated Phone Prices"},
        "{CMD}PhoneCompare <Name1> vs <Name2>": {"Help": "To Compare Two Phones"},
        "{CMD}PhonePhoto <Name>": {"Help": "To Get Photos Of A Phone"},
        "{CMD}PhoneAlert <Name> / <Million>": {
            "Help": "To Be Notified When The Price Drops To A Target",
            "Input": {"<Million>": "Target Price In Million Toman"},
        },
        "{CMD}PhoneAlerts": {"Help": "To List Your Price Alerts"},
        "{CMD}DelPhoneAlert <Number>": {"Help": "To Delete A Price Alert"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notfound": "**{STR} No Phone Was Found!**",
    "failed": "**{STR} Could Not Get Phone Data:** `{}`",
    "nosection": "**{STR} Section Not Found. Available:** {}",
    "usage": "**{STR} Usage:** `{}`",
    "noprice": "**{STR} No Shop Price Is Available For** `{}`",
    "alertadd": "**{STR} Alert Saved:** `{}` ≤ `{}`",
    "noalerts": "**{STR} You Have No Price Alerts!**",
    "maxalerts": "**{STR} Alert Limit Reached ( {} )!**",
    "alertdel": "**{STR} Alert Deleted:** `{}`",
    "alerthit": "**{STR} Price Alert!**\n\n`{}`\n**֍ Price:** `{}`\n**֍ Target:** `{}`\n{}",
}

BASE = "https://www.mobile.ir"
BRANDS = {
    "apple": 7, "samsung": 2, "xiaomi": 117, "huawei": 111, "honor": 123, "nokia": 1, "sony": 44,
    "htc": 22, "lenovo": 115, "motorola": 30, "google": 118, "asus": 8, "oppo": 120, "oneplus": 119,
    "lg": 26, "vivo": 121, "realme": 126, "zte": 116, "glx": 108, "nothing": 127, "meizu": 122,
    "اپل": 7, "سامسونگ": 2, "شیائومی": 117, "هواوی": 111, "آنر": 123, "نوکیا": 1,
}
TOROB = "https://api.torob.com/v4/base-product/search/"
TOROB_PHONES = 94
ALERT_KEY = "PHONE_ALERTS"
MAX_ALERTS = 20
LIMIT = 4000


def clean(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text).replace("`", "'").replace("*", "")
    return re.sub(r"\s+", " ", text).strip()


def money(value):
    return f"{int(value):,} Toman"


def fit(lines):
    out, size = [], 0
    for line in lines:
        if size + len(line) + 1 > LIMIT:
            out.append("...")
            break
        out.append(line)
        size += len(line) + 1
    return "\n".join(out)


async def fetch(url, params=None, ttl=600):
    response = await httpclient.acached_get(url, ttl=ttl, params=params)
    response.raise_for_status()
    response.encoding = "utf-8"
    return response.text


async def search(query):
    """Return [(id, slug path, name)] of phones matching the query."""
    page = await fetch(f"{BASE}/phones/search.aspx", {"terms": query}, ttl=3600)
    found = {}
    pattern = r'<h4><a href="(/phones/specifications-(\d+)-([^"]+)\.aspx)">(.*?)</a></h4>'
    for path, pid, slug, title in re.findall(pattern, page, re.S):
        brand = slug.split("-")[0].title()
        title = clean(title)
        if not title.lower().startswith(brand.lower()):
            title = f"{brand} {title}"
        found.setdefault(pid, (pid, path, title))
    words = query.lower().split()
    # exact and shortest names first, so "galaxy s24" does not open the Ultra
    return sorted(found.values(), key=lambda item: (
        not all(w in item[2].lower() for w in words), len(item[2]) if all(w in item[2].lower() for w in words) else 0))


def parse_page(page):
    info = {"price": None, "rating": None, "image": None, "sections": []}
    match = re.search(r'<div class="price">\s*<a [^>]*>(.*?)</a>', page, re.S)
    if match:
        info["price"] = clean(match.group(1))
    match = re.search(r"<span>([\d.]+)</span> از <span>10</span>\s*</strong>\s*\(<span>(\d+)</span>", page)
    if match:
        info["rating"] = f"{match.group(1)}/10 ({match.group(2)} Votes)"
    match = re.search(r'src="(//s\.mobile\.ir/Static/cache/prd/\d+-main[^"]+)"', page)
    if match:
        info["image"] = "https:" + match.group(1)
    start = page.find("product-spec")
    if start >= 0:
        for block in re.split(r"<h3>", page[start:])[1:]:
            title = clean(block.split("<span", 1)[0])
            rows = [(clean(k), clean(v)) for k, v in re.findall(
                r"<li>\s*<span>(.*?)</span>\s*<strong>(.*?)</strong>", block, re.S)]
            if title and rows:
                info["sections"].append((title, rows))
    return info


async def load_phone(query):
    results = await search(query)
    if not results:
        return None
    pid, path, name = results[0]
    info = parse_page(await fetch(BASE + path, ttl=900))
    info.update(id=pid, path=path, name=name, url=BASE + path)
    return info


async def price_rows(**params):
    """Rows of the mobile.ir price list: (name, toman, shop, shop-page url)."""
    base = {"brandid": 0, "terms": "", "duration": 14, "pagesize": 100, "price_from": -1,
            "price_to": -1, "provinceid": 0, "shopid": 0, "sort": "date", "dir": "desc", "submit": "x"}
    base.update(params)
    page = await fetch(f"{BASE}/phones/prices.aspx", base, ttl=300)
    table = page[page.find('id="price_table"'):]
    rows = []
    for block in re.split(r"<tr\s", table)[1:]:
        name = re.search(r'<a href="([^"]+)"[^>]*class="phone">(.*?)</a>', block, re.S)
        price = re.search(r'<td class="price"><a [^>]*>\s*([\d,]+)', block)
        if not name or not price:
            continue
        shop = re.search(r'class="shop">(.*?)</a>', block, re.S)
        rows.append((clean(name.group(2)), int(price.group(1).replace(",", "")),
                     clean(shop.group(1)) if shop else "-", BASE + name.group(1)))
    return rows


def unique_models(rows):
    """Keep the cheapest offer of every model."""
    best = {}
    for row in rows:
        if row[0] not in best or row[1] < best[row[0]][1]:
            best[row[0]] = row
    return list(best.values())


def model_lines(rows, limit=30):
    return [f"• [{name}]({url}) — `{money(price)}`" for name, price, _shop, url in rows[:limit]]


async def lowest_price(name):
    """Cheapest current offer whose model name equals ``name``."""
    rows = await price_rows(terms=name, duration=14, pagesize=200)
    exact = [r for r in rows if r[0].lower() == name.lower()]
    return min(exact, key=lambda r: r[1]) if exact else None


def command(func):
    """Show the wait message and report any source failure to the user."""
    async def wrapper(event):
        await event.edit(client.STRINGS["wait"])
        try:
            await func(event, client.getstrings(STRINGS))
        except Exception as exc:
            client.LOGS.warning("Mobile plugin failed", exc_info=True)
            await event.edit(client.getstrings(STRINGS)["failed"].format(str(exc).replace("`", "'")[:150]))
    wrapper.__module__ = func.__module__
    wrapper.__name__ = func.__name__
    return wrapper


async def show(event, lines):
    await event.edit(fit(lines), link_preview=False)


@client.Command(command="Phone (.+)")
@command
async def phone(event, strings):
    info = await load_phone(event.pattern_match.group(1).strip())
    if not info:
        return await event.edit(strings["notfound"])
    lines = [f"**֍ {info['name']}**", ""]
    lines.append(f"**֍ Price:** `{info['price'] or '-'}`")
    lines.append(f"**֍ Rating:** `{info['rating'] or '-'}`")
    wanted = ("تاریخ معرفی", "وزن", "اندازه", "رزولوشن", "وضوح", "سیستم عامل", "تراشه", "پردازنده",
              "حافظه داخلی", "رم", "دوربین", "ظرفیت", "باتری")
    picked = []
    for _title, rows in info["sections"]:
        picked += [(k, v) for k, v in rows if any(w in k for w in wanted)]
    lines += [""] + [f"▪️ **{k}:** {v[:150]}" for k, v in picked[:14]]
    lines += ["", f"[mobile.ir]({info['url']})"]
    await show(event, lines)


@client.Command(command="PhoneSpecs (.+)")
@command
async def phonespecs(event, strings):
    info = await load_phone(event.pattern_match.group(1).strip())
    if not info or not info["sections"]:
        return await event.edit(strings["notfound"])
    parts, chunk = [], f"**֍ {info['name']}**\n"
    for title, rows in info["sections"]:
        block = f"\n**◆ {title}**\n" + "\n".join(f"• {k}: {v[:200]}" for k, v in rows)
        if len(chunk) + len(block) > LIMIT:
            parts.append(chunk)
            chunk = ""
        chunk += block[:LIMIT]
    parts.append(chunk)
    await event.edit(parts[0])
    for part in parts[1:4]:
        await event.respond(part)


@client.Command(command="PhoneSpec ([^/]+)/(.+)")
@command
async def phonespec(event, strings):
    info = await load_phone(event.pattern_match.group(1).strip())
    if not info:
        return await event.edit(strings["notfound"])
    wanted = event.pattern_match.group(2).strip()
    found = [(t, r) for t, r in info["sections"] if wanted in t]
    if not found:
        return await event.edit(strings["nosection"].format(", ".join(t for t, _ in info["sections"])))
    lines = [f"**֍ {info['name']}**"]
    for title, rows in found:
        lines += ["", f"**◆ {title}**"] + [f"• {k}: {v}" for k, v in rows]
    await show(event, lines)


@client.Command(command="PhoneSearch (.+)")
@command
async def phonesearch(event, strings):
    results = await search(event.pattern_match.group(1).strip())
    if not results:
        return await event.edit(strings["notfound"])
    lines = ["**֍ Phones:**", ""]
    lines += [f"**{n}.** [{name}]({BASE + path})" for n, (_pid, path, name) in enumerate(results[:30], 1)]
    await show(event, lines)


@client.Command(command="PhonePrice (.+)")
@command
async def phoneprice(event, strings):
    query = event.pattern_match.group(1).strip()
    rows = await price_rows(terms=query, pagesize=200)
    if not rows:
        return await event.edit(strings["noprice"].format(query))
    rows.sort(key=lambda r: (r[0].lower() != query.lower(), len(r[0]), r[1]))
    lines = [f"**֍ Shop Prices:** `{query}`", ""]
    lines += [f"• [{name}]({url}) — `{money(price)}` — {shop}" for name, price, shop, url in rows[:30]]
    await show(event, lines)


@client.Command(command="PhoneTorob (.+)")
@command
async def phonetorob(event, strings):
    query = event.pattern_match.group(1).strip()
    response = await httpclient.acached_get(
        TOROB, ttl=300, params={"q": query, "page": 0, "size": 24, "category": TOROB_PHONES})
    response.raise_for_status()
    items = [i for i in response.json().get("results", []) if i.get("price")]
    if not items:
        return await event.edit(strings["notfound"])
    lines = [f"**֍ Torob:** `{query}`", ""]
    seen = set()
    for item in items:
        name = clean(item.get("name1")).replace("[", "(").replace("]", ")")
        if name in seen:
            continue
        seen.add(name)
        url = "https://torob.com" + item.get("web_client_absolute_url", "")
        lines.append(f"• [{name}]({url}) — `{clean(item.get('price_text'))}`")
    await show(event, lines[:17])


@client.Command(command="PhoneBudget (\\d+)(?:\\s*-\\s*(\\d+))?(?:\\s+(\\S+))?")
@command
async def phonebudget(event, strings):
    first, second, brand = event.pattern_match.groups()
    low, high = (int(first), int(second)) if second else (0, int(first))
    low, high = sorted((low, high))
    brandid = BRANDS.get((brand or "").lower(), 0)
    # the site expects thousands of Toman; commands use millions
    rows = await price_rows(brandid=brandid, price_from=low * 1000 or -1, price_to=high * 1000,
                            sort="price", dir="desc", pagesize=200)
    rows = [r for r in unique_models(rows) if low * 1_000_000 <= r[1] <= high * 1_000_000]
    if not rows:
        return await event.edit(strings["notfound"])
    rows.sort(key=lambda r: -r[1])
    title = f"**֍ Phones From {low} To {high} Million Toman**"
    await show(event, [title, ""] + model_lines(rows))


@client.Command(command="PhoneBrand (\\S+)")
@command
async def phonebrand(event, strings):
    brand = event.pattern_match.group(1).lower()
    if brand not in BRANDS:
        names = ", ".join(f"`{b}`" for b in BRANDS if b.isascii())
        return await event.edit(strings["usage"].format("PhoneBrand <Brand>") + "\n" + names)
    rows = unique_models(await price_rows(brandid=BRANDS[brand], pagesize=200))
    if not rows:
        return await event.edit(strings["notfound"])
    await show(event, [f"**֍ {brand.title()} Prices**", ""] + model_lines(rows))


@client.Command(command="PhoneNew")
@command
async def phonenew(event, strings):
    rows = unique_models(await price_rows(duration=3, pagesize=100))
    if not rows:
        return await event.edit(strings["notfound"])
    await show(event, ["**֍ Latest Phone Prices**", ""] + model_lines(rows))


@client.Command(command="PhoneCompare (.+?) vs (.+)")
@command
async def phonecompare(event, strings):
    first, second = await asyncio.gather(
        load_phone(event.pattern_match.group(1).strip()), load_phone(event.pattern_match.group(2).strip()))
    if not first or not second:
        return await event.edit(strings["notfound"])
    other = {(t, k): v for t, rows in second["sections"] for k, v in rows}
    lines = [f"**֍ {first['name']}  Vs  {second['name']}**", "",
             f"**֍ Price:** 1️⃣ {first['price'] or '-'} | 2️⃣ {second['price'] or '-'}",
             f"**֍ Rating:** 1️⃣ {first['rating'] or '-'} | 2️⃣ {second['rating'] or '-'}"]
    for title, rows in first["sections"]:
        diff = [(k, v, other[(title, k)]) for k, v in rows if (title, k) in other and other[(title, k)] != v]
        if diff:
            lines += ["", f"**◆ {title}**"]
            for key, a, b in diff:
                lines += [f"**{key}**", f"1️⃣ {a[:90]}", f"2️⃣ {b[:90]}"]
    await show(event, lines)


@client.Command(command="PhonePhoto (.+)")
@command
async def phonephoto(event, strings):
    results = await search(event.pattern_match.group(1).strip())
    if not results:
        return await event.edit(strings["notfound"])
    pid, path, name = results[0]
    page = await fetch(BASE + path.replace("specifications-", "photos-"), ttl=900)
    links = list(dict.fromkeys(re.findall(
        rf"//s\.mobile\.ir/Static/cache/prd/{pid}-[^\"' ]+_610_710\.jpg", page)))[:8]
    if not links:
        return await event.edit(strings["notfound"])
    files = []
    try:
        for link in links:
            response = await httpclient.aget("https:" + link)
            if response.status_code != 200:
                continue
            path_ = os.path.join(str(event.client.PATH), f"phone-{secrets.token_hex(4)}.jpg")
            with open(path_, "wb") as handle:
                handle.write(response.content)
            files.append(path_)
        if not files:
            return await event.edit(strings["notfound"])
        await event.client.send_file(event.chat_id, files, caption=f"**֍ {name}**")
        await event.delete()
    finally:
        for item in files:
            if os.path.exists(item):
                os.remove(item)


@client.Command(command="PhoneAlert ([^/]+)/\\s*(\\d+(?:\\.\\d+)?)")
@command
async def phonealert(event, strings):
    query = event.pattern_match.group(1).strip()
    target = int(float(event.pattern_match.group(2)) * 1_000_000)
    alerts = event.client.DB.get_key(ALERT_KEY) or []
    if len(alerts) >= MAX_ALERTS:
        return await event.edit(strings["maxalerts"].format(MAX_ALERTS))
    results = await search(query)
    if not results:
        return await event.edit(strings["notfound"])
    name = results[0][2]
    alerts.append({"name": name, "target": target, "chat": event.chat_id})
    event.client.DB.set_key(ALERT_KEY, alerts)
    await event.edit(strings["alertadd"].format(name, money(target)))


@client.Command(command="PhoneAlerts")
async def phonealerts(event):
    strings = client.getstrings(STRINGS)
    alerts = event.client.DB.get_key(ALERT_KEY) or []
    if not alerts:
        return await event.edit(strings["noalerts"])
    lines = ["**֍ Price Alerts:**", ""]
    lines += [f"**{n}.** `{a['name']}` ≤ `{money(a['target'])}`" for n, a in enumerate(alerts, 1)]
    await event.edit("\n".join(lines))


@client.Command(command="DelPhoneAlert (\\d+)")
async def delphonealert(event):
    strings = client.getstrings(STRINGS)
    alerts = event.client.DB.get_key(ALERT_KEY) or []
    index = int(event.pattern_match.group(1)) - 1
    if not 0 <= index < len(alerts):
        return await event.edit(strings["noalerts"])
    removed = alerts.pop(index)
    event.client.DB.set_key(ALERT_KEY, alerts)
    await event.edit(strings["alertdel"].format(removed["name"]))


async def check_phone_alerts():
    started = time.monotonic()
    for app in list(client.clients.values()):
        for alert in list(app.DB.get_key(ALERT_KEY) or []):
            if time.monotonic() - started > 600:
                return
            try:
                row = await lowest_price(alert["name"])
                if not row or row[1] > alert["target"]:
                    continue
                text = client.getstrings(STRINGS)["alerthit"].format(
                    alert["name"], money(row[1]), money(alert["target"]), row[3])
                await app.send_message(alert["chat"], text)
                fresh = app.DB.get_key(ALERT_KEY) or []
                if alert in fresh:
                    fresh.remove(alert)
                    app.DB.set_key(ALERT_KEY, fresh)
            except Exception:
                client.LOGS.warning("Phone alert check failed", exc_info=True)


client.scheduler.add_job(check_phone_alerts, "interval", hours=1, id="phone_alerts", replace_existing=True)
