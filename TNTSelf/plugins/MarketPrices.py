"""Market Prices — gold, coin, silver, currency and crypto quotes from TGJU.

Combines the former GoldPrice and CoinPrice plugins (SGold / SCoin) and adds a
market dashboard, gold-fund list, price changes, gold & coin calculators, a
bubble estimate and stale-cache fallback when TGJU is unreachable.
"""
from __future__ import annotations

import asyncio
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import requests
from bs4 import BeautifulSoup

from TNTSelf import client

__NAME__ = "Market Prices"
SOURCES = {
    "gold": "https://www.tgju.org/gold-chart",
    "coin": "https://www.tgju.org/coin",
    "currency": "https://www.tgju.org/currency",
    "home": "https://www.tgju.org/",
}
CACHE_TTL = 60
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36",
           "Accept-Language": "fa,en;q=0.8"}
TEHRAN = timezone(timedelta(hours=3, minutes=30))

# slug, emoji, English label
GOLD_ITEMS = [
    ("geram18", "🥇", "18K gold (gram)"),
    ("geram24", "🥇", "24K gold (gram)"),
    ("mesghal", "⚖️", "Mesghal"),
    ("gold_futures", "🔥", "Melted gold (cash)"),
    ("gold_mini_size", "♻️", "Used gold (gram)"),
    ("silver_999", "🥈", "Silver 999 (gram)"),
    ("silver_925", "🥈", "Silver 925 (gram)"),
]
COIN_ITEMS = [
    ("retail_sekee", "🪙", "Emami coin"),
    ("retail_sekeb", "🪙", "Bahar Azadi coin"),
    ("retail_nim", "🪙", "Half coin"),
    ("retail_rob", "🪙", "Quarter coin"),
    ("retail_gerami", "🪙", "Gram coin"),
]
BUBBLES = {"retail_sekee": "coin_blubber", "retail_sekeb": "sekeb_blubber", "retail_nim": "nim_blubber",
           "retail_rob": "rob_blubber", "retail_gerami": "gerami_blubber"}
CURRENCY_ITEMS = [("dollar_rl", "💵", "US Dollar"), ("eur", "💶", "Euro"),
                  ("gbp", "💷", "Pound"), ("aed", "🇦🇪", "Dirham"), ("try", "🇹🇷", "Lira")]
WORLD_ITEMS = [("ons", "🌍", "Gold ounce (USD)"), ("silver", "🌍", "Silver ounce (USD)"),
               ("crypto-bitcoin", "₿", "Bitcoin (USD)")]
COIN_ALIASES = {"emami": "retail_sekee", "bahar": "retail_sekeb", "nim": "retail_nim", "rob": "retail_rob",
                "geram": "retail_gerami", "gerami": "retail_gerami"}

__INFO__ = {
    "Help": "Iranian gold, coin, silver, currency and crypto market from TGJU, with changes, bubbles and calculators.",
    "Commands": {
        "{CMD}SMarket": {"Help": "Market dashboard: gold, coin, dollar, euro, world ounce and Bitcoin."},
        "{CMD}SGold": {"Help": "Gold & silver prices with daily change."},
        "{CMD}SCoin": {"Help": "Coin prices with bubble estimate."},
        "{CMD}SGoldFunds": {"Help": "Gold ETF funds list (IME)."},
        "{CMD}SGoldCalc <Grams> [Carat]": {"Help": "Value of gold by gram and carat (default 18).", 
                                           "Input": {"<Grams>": "Weight in grams", "[Carat]": "Carat 1-24"}},
        "{CMD}SCoinCalc <Count> <Type>": {"Help": "Value of coins. Types: emami, bahar, nim, rob, geram.", 
                                          "Input": {"<Count>": "Number of coins", "<Type>": "Coin type"}},
    },
}
client.HELP.update({__NAME__: __INFO__})

_CACHE: dict = {}
_CACHE_AT = 0.0
_DIGITS = str.maketrans("\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669\u066b\u066c", "01234567890123456789.,")



def _num(text):
    text = str(text or "").translate(_DIGITS).replace(",", "").replace(" ", "")
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    if not match:
        return None
    value = float(match.group())
    return int(value) if value.is_integer() else value


def _parse(html):
    soup = BeautifulSoup(html, "html.parser")
    rows = {}
    for row in soup.select("tr[data-market-nameslug]"):
        slug = (row.get("data-market-nameslug") or "").replace("price_", "")
        cells = row.find_all(["th", "td"])
        if not slug or len(cells) < 2:
            continue
        name = cells[0].get_text(" ", strip=True)
        price = _num(cells[1].get_text(" ", strip=True))
        if price is None or slug in rows:
            continue
        change, pct, direction = 0, 0.0, ""
        if len(cells) > 2:
            span = cells[2].find("span")
            text = cells[2].get_text(" ", strip=True)
            direction = " ".join(span.get("class", [])) if span else ""
            m = re.search(r"\(([\d.,]+)%\)\s*([\d.,]+)", text.translate(_DIGITS))
            if m:
                pct = _num(m.group(1)) or 0.0
                change = _num(m.group(2)) or 0
        sign = -1 if "low" in direction else 1
        rows[slug] = {"slug": slug, "name": name, "price": price, "change": sign * change, "pct": sign * float(pct),
                      "low": _num(cells[3].get_text()) if len(cells) > 3 else None,
                      "high": _num(cells[4].get_text()) if len(cells) > 4 else None}
    return rows


def _fetch(url):
    response = requests.get(url, headers=HEADERS, timeout=(7, 18))
    response.raise_for_status()
    return _parse(response.text)


def fetch_market_data(force=False):
    """Return {slug: row}. Falls back to stale cache if TGJU is unreachable."""
    global _CACHE, _CACHE_AT
    if not force and _CACHE and time.monotonic() - _CACHE_AT < CACHE_TTL:
        return _CACHE
    merged, ok = {}, False
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(_fetch, url) for url in SOURCES.values()]
        for future in futures:
            try:
                for slug, row in future.result().items():
                    merged.setdefault(slug, row)
                ok = True
            except Exception:
                client.LOGS.warning("TGJU request failed", exc_info=True)
    if ok and merged:
        _CACHE, _CACHE_AT = merged, time.monotonic()
        return merged
    if _CACHE:
        return _CACHE
    raise RuntimeError("TGJU unreachable")


def _toman(rial):
    return f"{int(rial) // 10:,}"


def _fmt(row, usd=False):
    value = row["price"]
    text = f"{value:,.2f}$" if usd else _toman(value) + (" T")
    arrow = "🟢▲" if row["change"] > 0 else "🔴▼" if row["change"] < 0 else "⚪️"
    pct = f" {arrow} {abs(row['pct']):.2f}%" if row["change"] else f" {arrow}"
    return text + pct


def _lines(data, items, usd=False):
    out = []
    for slug, emoji, en in items:
        row = data.get(slug)
        if row:
            out.append(f"{emoji} **{en}**: {_fmt(row, usd)}")
    return out


def _stamp():
    now = datetime.now(TEHRAN).strftime("%Y-%m-%d %H:%M")
    return ("🕒 " + ("Tehran time: ") + now + "\n🔗 tgju.org")


def render_gold(data):
    out = ["🥇 **" + ("Gold & Silver") + "**", ""] + _lines(data, GOLD_ITEMS)
    world = _lines(data, WORLD_ITEMS[:2], usd=True)
    if world:
        out += ["", "**" + ("World market") + "**"] + world
    b = data.get("gold_17_transfer")
    if b:
        out += ["", ("📌 Melted-gold bubble: ") + _toman(b["price"]) + (" T")]
    return "\n".join(out + ["", _stamp()])


def render_coin(data):
    out = ["🪙 **" + ("Coin prices") + "**", ""]
    for slug, emoji, en in COIN_ITEMS:
        row = data.get(slug)
        if not row:
            continue
        line = f"{emoji} **{en}**: {_fmt(row)}"
        bubble = data.get(BUBBLES.get(slug, ""))
        if bubble:
            line += f"\n   💨 Bubble: {_toman(bubble['price'])}"
        out.append(line)
    old = _lines(data, [("sekee_down", "📜", "Emami (pre-86)"), ("nim_down", "📜", "Half (pre-86)"),
                        ("rob_down", "📜", "Quarter (pre-86)")])
    if old:
        out += ["", "**" + ("Older coins") + "**"] + old
    return "\n".join(out + ["", _stamp()])


def render_market(data):
    out = ["📈 **" + ("Iran Market Dashboard") + "**", ""]
    for title_en, items, usd in (("Currency", CURRENCY_ITEMS, False), ("Gold", GOLD_ITEMS[:3], False),
                                          ("Coin", COIN_ITEMS[:3], False), ("World", WORLD_ITEMS, True)):
        lines = _lines(data, items, usd)
        if lines:
            out += ["**" + (title_en) + "**"] + lines + [""]
    return "\n".join(out + [_stamp()])[:3900]


def render_funds(data):
    funds = [r for r in data.values() if r["slug"].startswith("ime_fund_")]
    out = ["🏦 **" + ("Gold funds") + f"** ({len(funds)})", ""]
    for r in sorted(funds, key=lambda x: -x["price"])[:30]:
        out.append(f"• {r['name']}: {r['price']:,} " + ("IRR"))
    return "\n".join(out + ["", _stamp()])[:3900]


async def _run(event, render, **kw):
    await event.edit("⏳ Fetching market prices...")
    try:
        data = await asyncio.to_thread(fetch_market_data)
        await event.edit(render(data, **kw) if kw else render(data), link_preview=False)
    except Exception as exc:
        client.LOGS.warning("Market prices failed: %s", exc)
        await event.edit("❌ Could not reach TGJU. Try again shortly.")


@client.Command(command=r"SMarket")
async def market_dashboard(event):
    await _run(event, render_market)


@client.Command(command=r"SGold")
async def gold_prices(event):
    await _run(event, render_gold)


@client.Command(command=r"SCoin")
async def coin_prices(event):
    await _run(event, render_coin)


@client.Command(command=r"SGoldFunds")
async def gold_funds(event):
    await _run(event, render_funds)


@client.Command(command=r"SGoldCalc\s+([\d.,\u06f0-\u06f9]+)(?:\s+(\d{1,2}))?")
async def gold_calc(event):
    grams = _num(event.pattern_match.group(1))
    carat = int(event.pattern_match.group(2) or 18)
    if not grams or grams <= 0 or not 1 <= carat <= 24:
        return await event.edit("❌ Invalid weight or carat.")
    try:
        data = await asyncio.to_thread(fetch_market_data)
        base = (data.get("geram24") or {}).get("price") or ((data.get("geram18") or {}).get("price", 0) * 24 / 18)
        if not base:
            raise RuntimeError("no price")
        total = base * carat / 24 * grams
        text = (f"🧮 **Gold calculator**\n\n⚖️ {grams:g} g · {carat}K\n"
                f"💰 **{_toman(total)}** Toman\n\n_Spot price only; excludes making fee and VAT_")
        await event.edit(text)
    except Exception:
        await event.edit("❌ Could not fetch prices.")


@client.Command(command=r"SCoinCalc\s+(\d+)\s+(\S+)")
async def coin_calc(event):
    count = int(event.pattern_match.group(1))
    slug = COIN_ALIASES.get(event.pattern_match.group(2).lower())
    if not slug or not 0 < count <= 100000:
        return await event.edit("❌ Invalid type or count; use emami / bahar / nim / rob / geram")
    try:
        data = await asyncio.to_thread(fetch_market_data)
        row = data[slug]
        label = next(i[2] for i in COIN_ITEMS if i[0] == slug)
        await event.edit(f"🧮 **Coin calculator**\n\n🪙 {count} × {label}\n"
                         f"💰 **{_toman(row['price'] * count)}** Toman")
    except Exception:
        await event.edit("❌ Could not fetch prices.")
