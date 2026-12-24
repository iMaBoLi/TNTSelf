"""Market Prices — gold, coin, silver, currency and crypto quotes in one plugin.

Combines the former GoldPrice, CoinPrice, CurrencyPrice and CryptoPrice plugins
(SGold / SCoin / SCurrency / SOCurrency / SCrypto) and adds a market dashboard,
gold-fund list, price changes, calculators, a currency converter, price search,
a bubble estimate and stale-cache fallback when a source is unreachable.
"""
from __future__ import annotations

import asyncio
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import requests
from TNTSelf.functions import httpclient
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
    ("geram18", "🥇", "18K Gold (Gram)"),
    ("geram24", "🥇", "24K Gold (Gram)"),
    ("mesghal", "⚖️", "Mesghal"),
    ("gold_futures", "🔥", "Melted Gold (Cash)"),
    ("gold_mini_size", "♻️", "Used Gold (Gram)"),
    ("silver_999", "🥈", "Silver 999 (Gram)"),
    ("silver_925", "🥈", "Silver 925 (Gram)"),
]
COIN_ITEMS = [
    ("retail_sekee", "🪙", "Emami Coin"),
    ("retail_sekeb", "🪙", "Bahar Azadi Coin"),
    ("retail_nim", "🪙", "Half Coin"),
    ("retail_rob", "🪙", "Quarter Coin"),
    ("retail_gerami", "🪙", "Gram Coin"),
]
BUBBLES = {"retail_sekee": "coin_blubber", "retail_sekeb": "sekeb_blubber", "retail_nim": "nim_blubber",
           "retail_rob": "rob_blubber", "retail_gerami": "gerami_blubber"}
CURRENCY_ITEMS = [("dollar_rl", "💵", "US Dollar"), ("eur", "💶", "Euro"),
                  ("gbp", "💷", "Pound"), ("aed", "🇦🇪", "Dirham"), ("try", "🇹🇷", "Lira")]
WORLD_ITEMS = [("ons", "🌍", "Gold Ounce (USD)"), ("silver", "🌍", "Silver Ounce (USD)"),
               ("crypto-bitcoin", "₿", "Bitcoin (USD)")]
COIN_ALIASES = {"emami": "retail_sekee", "bahar": "retail_sekeb", "nim": "retail_nim", "rob": "retail_rob",
                "geram": "retail_gerami", "gerami": "retail_gerami"}

__INFO__ = {
    "Help": "Iranian Gold, Coin, Silver, Currency And Crypto Market From TGJU, With Changes, Bubbles And Calculators.",
    "Commands": {
        "{CMD}SMarket": {"Help": "Market Dashboard: Gold, Coin, Dollar, Euro, World Ounce And Bitcoin."},
        "{CMD}SGold": {"Help": "Gold & Silver Prices With Daily Change."},
        "{CMD}SCoin": {"Help": "Coin Prices With Bubble Estimate."},
        "{CMD}SGoldFunds": {"Help": "Gold ETF Funds List (IME)."},
        "{CMD}SGoldCalc <Grams> [Carat]": {"Help": "Value Of Gold By Gram And Carat (Default 18).", 
                                           "Input": {"<Grams>": "Weight In Grams", "[Carat]": "Carat 1-24"}},
        "{CMD}SCoinCalc <Count> <Type>": {"Help": "Value Of Coins. Types: Emami, Bahar, Nim, Rob, Geram.", 
                                          "Input": {"<Count>": "Number Of Coins", "<Type>": "Coin Type"}},
        "{CMD}SCurrency": {"Help": "Main Currency Prices (Dollar, Euro, Pound, Dirham, Lira ...) With Daily Change."},
        "{CMD}SOCurrency": {"Help": "Other (Minor) Currency Prices."},
        "{CMD}SConvert <Amount> <From> <To>": {
            "Help": "Convert Between Currencies And Toman At The Market Rate.",
            "Input": {"<Amount>": "Amount To Convert", "<From>": "Code Like USD, EUR Or TMN (Toman)", "<To>": "Target Code"}},
        "{CMD}SCrypto": {"Help": "Best Crypto Prices In Toman And USD."},
        "{CMD}SCrypto <Crypto>": {"Help": "Price Of One Crypto With Daily Range And Change.",
                                  "Input": {"<Crypto>": "Symbol Like Btc, Eth, Ton"}},
        "{CMD}SCryptoCalc <Amount> <Crypto>": {"Help": "Value Of An Amount Of Crypto In USD And Toman.",
                                               "Input": {"<Amount>": "Amount Of Coins", "<Crypto>": "Symbol Like Btc"}},
        "{CMD}SPrice <Name>": {"Help": "Search Any Tracked Price By Name Or Code.", "Input": {"<Name>": "For Example Dollar, Ons, Sekee"}},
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
    response = httpclient.cached_get(url, ttl=60, headers=HEADERS, timeout=(7, 18))
    response.raise_for_status()
    return _parse(response.text)


def fetch_market_data(force=False):
    """Return {slug: row}. Falls back to stale cache if TGJU is unreachable."""
    global _CACHE, _CACHE_AT
    if not force and _CACHE and time.monotonic() - _CACHE_AT < CACHE_TTL:
        return _CACHE
    merged, ok = {}, False
    with ThreadPoolExecutor(max_workers=5) as pool:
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
    raise RuntimeError("TGJU Unreachable")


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
    return ("🕒 " + ("Tehran Time: ") + now + "\n🔗 tgju.org")


def render_gold(data):
    out = ["🥇 **" + ("Gold & Silver") + "**", ""] + _lines(data, GOLD_ITEMS)
    world = _lines(data, WORLD_ITEMS[:2], usd=True)
    if world:
        out += ["", "**" + ("World Market") + "**"] + world
    b = data.get("gold_17_transfer")
    if b:
        out += ["", ("📌 Melted-gold Bubble: ") + _toman(b["price"]) + (" T")]
    return "\n".join(out + ["", _stamp()])


def render_coin(data):
    out = ["🪙 **" + ("Coin Prices") + "**", ""]
    for slug, emoji, en in COIN_ITEMS:
        row = data.get(slug)
        if not row:
            continue
        line = f"{emoji} **{en}**: {_fmt(row)}"
        bubble = data.get(BUBBLES.get(slug, ""))
        if bubble:
            line += f"\n   💨 Bubble: {_toman(bubble['price'])}"
        out.append(line)
    old = _lines(data, [("sekee_down", "📜", "Emami (Pre-86)"), ("nim_down", "📜", "Half (Pre-86)"),
                        ("rob_down", "📜", "Quarter (Pre-86)")])
    if old:
        out += ["", "**" + ("Older Coins") + "**"] + old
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
    out = ["🏦 **" + ("Gold Funds") + f"** ({len(funds)})", ""]
    for r in sorted(funds, key=lambda x: -x["price"])[:30]:
        out.append(f"• {r['name']}: {r['price']:,} " + ("IRR"))
    return "\n".join(out + ["", _stamp()])[:3900]


async def _run(event, render, **kw):
    await event.edit("**֍ ⏳ Fetching Market Prices...**")
    try:
        data = await asyncio.to_thread(fetch_market_data)
        await event.edit(render(data, **kw) if kw else render(data), link_preview=False)
    except Exception as exc:
        client.LOGS.warning("Market prices failed: %s", exc)
        await event.edit("**֍ ❌ Could Not Reach TGJU. Try Again Shortly.**")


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
        return await event.edit("**֍ ❌ Invalid Weight Or Carat.**")
    try:
        data = await asyncio.to_thread(fetch_market_data)
        base = (data.get("geram24") or {}).get("price") or ((data.get("geram18") or {}).get("price", 0) * 24 / 18)
        if not base:
            raise RuntimeError("No Price")
        total = base * carat / 24 * grams
        text = (f"🧮 **Gold Calculator**\n\n⚖️ {grams:g} G · {carat}K\n"
                f"💰 **{_toman(total)}** Toman\n\n_Spot Price Only; Excludes Making Fee And VAT_")
        await event.edit(text)
    except Exception:
        await event.edit("**֍ ❌ Could Not Fetch Prices.**")


@client.Command(command=r"SCoinCalc\s+(\d+)\s+(\S+)")
async def coin_calc(event):
    count = int(event.pattern_match.group(1))
    slug = COIN_ALIASES.get(event.pattern_match.group(2).lower())
    if not slug or not 0 < count <= 100000:
        return await event.edit("**֍ ❌ Invalid Type Or Count; Use Emami / Bahar / Nim / Rob / Geram**")
    try:
        data = await asyncio.to_thread(fetch_market_data)
        row = data[slug]
        label = next(i[2] for i in COIN_ITEMS if i[0] == slug)
        await event.edit(f"🧮 **Coin Calculator**\n\n🪙 {count} × {label}\n"
                         f"💰 **{_toman(row['price'] * count)}** Toman")
    except Exception:
        await event.edit("**֍ ❌ Could Not Fetch Prices.**")


# ---- currency (former CurrencyPrice) -------------------------------------
CURRENCY_URLS = {False: "https://www.tgju.org/currency", True: "https://www.tgju.org/currency-minor"}
CURRENCY_NAMES = {
    "dollar_rl": ("US Dollar", "USD"), "eur": ("Euro", "EUR"), "gbp": ("British Pound", "GBP"), "aed": ("UAE Dirham", "AED"),
    "try": ("Turkish Lira", "TRY"), "chf": ("Swiss Franc", "CHF"), "cny": ("Chinese Yuan", "CNY"), "jpy": ("Japanese Yen", "JPY"),
    "krw": ("South Korean Won", "KRW"), "cad": ("Canadian Dollar", "CAD"), "aud": ("Australian Dollar", "AUD"),
    "nzd": ("New Zealand Dollar", "NZD"), "sgd": ("Singapore Dollar", "SGD"), "inr": ("Indian Rupee", "INR"),
    "pkr": ("Pakistani Rupee", "PKR"), "iqd": ("Iraqi Dinar", "IQD"), "syp": ("Syrian Pound", "SYP"), "afn": ("Afghan Afghani", "AFN"),
    "dkk": ("Danish Krone", "DKK"), "sek": ("Swedish Krona", "SEK"), "nok": ("Norwegian Krone", "NOK"), "sar": ("Saudi Riyal", "SAR"),
    "qar": ("Qatari Riyal", "QAR"), "omr": ("Omani Rial", "OMR"), "kwd": ("Kuwaiti Dinar", "KWD"), "bhd": ("Bahraini Dinar", "BHD"),
    "myr": ("Malaysian Ringgit", "MYR"), "thb": ("Thai Baht", "THB"), "hkd": ("Hong Kong Dollar", "HKD"), "rub": ("Russian Ruble", "RUB"),
    "azn": ("Azerbaijani Manat", "AZN"), "amd": ("Armenian Dram", "AMD"), "gel": ("Georgian Lari", "GEL"), "kgs": ("Kyrgyzstani Som", "KGS"),
    "tjs": ("Tajikistani Somoni", "TJS"), "tmt": ("Turkmenistani Manat", "TMT"),
}
_PAGE_CACHE: dict = {}


def _page(url, force=False):
    cached = _PAGE_CACHE.get(url)
    if not force and cached and time.monotonic() - cached[0] < CACHE_TTL:
        return cached[1]
    try:
        rows = _fetch(url)
    except Exception:
        if cached:
            return cached[1]
        raise
    _PAGE_CACHE[url] = (time.monotonic(), rows)
    return rows


def get_currency(minor=False):
    """{slug: {"name_en", "code", "price", "change", "pct"}} for the main or minor currency page (prices in Rial)."""
    out = {}
    for slug, row in _page(CURRENCY_URLS[bool(minor)]).items():
        name, code = CURRENCY_NAMES.get(slug, (slug.replace("_", " ").title(), slug.split("_")[0].upper()))
        out[slug] = {"name_en": name, "code": code, "price": row["price"], "change": row["change"], "pct": row["pct"]}
    return out


def _currency_rates():
    """Rial value of 1 unit of each currency code (TMN = 10 Rial)."""
    rates = {"TMN": 10, "IRR": 1, "RIAL": 1, "TOMAN": 10}
    for minor in (False, True):
        try:
            for item in get_currency(minor).values():
                rates.setdefault(item["code"], item["price"])
        except Exception:
            client.LOGS.warning("Currency page failed", exc_info=True)
    return rates


@client.Command(command="S(Currency|OCurrency)")
async def getcurrency(event):
    await event.edit("**֍ ⏳ Fetching Currency Prices...**")
    minor = event.pattern_match.group(1).lower() == "ocurrency"
    try:
        items = await asyncio.to_thread(get_currency, minor)
    except Exception as exc:
        client.LOGS.warning("Currency prices failed: %s", exc)
        return await event.edit("**֍ ❌ Could Not Reach TGJU. Try Again Shortly.**")
    if not items:
        return await event.edit("**֍ ❌ No Currency Prices Found.**")
    title = "Other Currency Prices" if minor else "Currency Prices"
    lines = []
    for item in list(items.values())[:60]:
        arrow = "🟢" if item["change"] > 0 else "🔴" if item["change"] < 0 else "⚪️"
        pct = f" {arrow} {abs(item['pct']):.2f}%" if item["change"] else ""
        lines.append(f"• {item['name_en']} (`{item['code']}`): **{_toman(item['price'])}** T{pct}")
    await event.edit("\n".join([f"💱 **{title}**", ""] + lines + ["", _stamp()])[:3900], link_preview=False)


@client.Command(command=r"SConvert\s+([\d.,\u06f0-\u06f9]+)\s+([A-Za-z]{3,5})\s+([A-Za-z]{3,5})")
async def currency_convert(event):
    amount = _num(event.pattern_match.group(1))
    src, dst = event.pattern_match.group(2).upper(), event.pattern_match.group(3).upper()
    if not amount or amount <= 0:
        return await event.edit("**֍ ❌ Invalid Amount.**")
    try:
        rates = await asyncio.to_thread(_currency_rates)
    except Exception:
        return await event.edit("**֍ ❌ Could Not Fetch Prices.**")
    if src not in rates or dst not in rates:
        known = ", ".join(sorted(set(rates) - {"IRR", "RIAL", "TOMAN"})[:40])
        return await event.edit(f"**֍ ❌ Unknown Code. Known: `{known}`**")
    value = amount * rates[src] / rates[dst]
    shown = f"{value:,.0f}" if value >= 100 else f"{value:,.4f}"
    await event.edit(f"💱 **Currency Converter**\n\n`{amount:g} {src}` = **{shown} {dst}**\n\n{_stamp()}")


@client.Command(command=r"SPrice\s+(.+)")
async def price_search(event):
    query = event.pattern_match.group(1).strip().lower().replace(" ", "_")
    await event.edit("**֍ ⏳ Fetching Market Prices...**")
    try:
        data = await asyncio.to_thread(fetch_market_data)
    except Exception:
        return await event.edit("**֍ ❌ Could Not Reach TGJU. Try Again Shortly.**")
    english = {slug: label for items in (GOLD_ITEMS, COIN_ITEMS, CURRENCY_ITEMS, WORLD_ITEMS) for slug, _, label in items}
    for slug, (name, code) in CURRENCY_NAMES.items():
        english.setdefault(slug, name)
    found = [slug for slug in data if query in slug or query in english.get(slug, "").lower().replace(" ", "_")]
    if not found:
        return await event.edit("**֍ ❌ Nothing Found. Try `dollar`, `ons`, `sekee`, `geram18` ...**")
    lines = []
    for slug in found[:15]:
        label = english.get(slug, slug)
        lines.append(f"• **{label}** (`{slug}`): {_fmt(data[slug], usd=slug in ('ons', 'silver') or slug.startswith('crypto-'))}")
    await event.edit("\n".join(["🔎 **Price Search**", ""] + lines + ["", _stamp()])[:3900], link_preview=False)


# ---- crypto (former CryptoPrice) -----------------------------------------
BEST_CRYPTOS = ["btc", "eth", "ton", "trx", "bnb", "doge", "not", "shib"]
NOBITEX = "https://api.nobitex.ir/market/stats"
COINGECKO = "https://api.coingecko.com/api/v3/coins/markets"


def _nobitex(symbols):
    response = httpclient.cached_get(NOBITEX, ttl=30, params={"srcCurrency": ",".join(symbols), "dstCurrency": "rls"}, headers=HEADERS, timeout=(6, 15))
    response.raise_for_status()
    data = response.json()
    if data.get("status") != "ok":
        raise RuntimeError(data.get("message", "Nobitex Error"))
    binance = (data.get("global") or {}).get("binance") or {}
    out = {}
    for sym in symbols:
        info = (data.get("stats") or {}).get(f"{sym}-rls")
        if not info:
            continue
        out[sym] = {"rial": float(info["latest"]), "usd": float(binance.get(sym) or 0) or None,
                    "high": float(info["dayHigh"]), "low": float(info["dayLow"]), "pct": float(info["dayChange"]), "source": "Nobitex"}
    return out


def _coingecko(symbols):
    response = httpclient.cached_get(COINGECKO, ttl=60, params={"vs_currency": "usd", "order": "market_cap_desc", "per_page": 250, "page": 1},
                            headers=HEADERS, timeout=(6, 20))
    response.raise_for_status()
    dollar = (fetch_market_data().get("dollar_rl") or {}).get("price")
    out = {}
    by_symbol = {}
    for coin in response.json():
        by_symbol.setdefault(coin["symbol"].lower(), coin)
    for sym in symbols:
        coin = by_symbol.get(sym)
        if not coin:
            continue
        usd = float(coin["current_price"])
        out[sym] = {"rial": usd * dollar if dollar else None, "usd": usd,
                    "high": (coin.get("high_24h") or 0) * (dollar or 0) or None, "low": (coin.get("low_24h") or 0) * (dollar or 0) or None,
                    "pct": float(coin.get("price_change_percentage_24h") or 0), "source": "CoinGecko"}
    return out


def fetch_crypto(symbols):
    """Prices for symbols; Nobitex first (Rial), CoinGecko (USD x dollar rate) as fallback."""
    try:
        found = _nobitex(symbols)
        if found:
            return found
    except Exception:
        client.LOGS.info("Nobitex unavailable, using CoinGecko", exc_info=True)
    return _coingecko(symbols)


def _cmoney(value, unit="T"):
    return "-" if value is None else (f"{int(value) // 10:,} {unit}")


def _cusd(value):
    if not value:
        return "-"
    return f"{value:,.2f}$" if value >= 1 else f"{value:.6f}$"


def _arrow(pct):
    return "🟢" if pct > 0 else "🔴" if pct < 0 else "⚪️"


@client.Command(command="SCrypto ?(.*)?")
async def cryptoprice(event):
    await event.edit("**֍ ⏳ Fetching Crypto Prices...**")
    query = (event.pattern_match.group(1) or "").strip().lower()
    symbols = [query] if query else BEST_CRYPTOS
    try:
        data = await asyncio.to_thread(fetch_crypto, symbols)
    except Exception as exc:
        client.LOGS.warning("Crypto prices failed: %s", exc)
        return await event.edit("**֍ ❌ Could Not Fetch Crypto Prices. Try Again Shortly.**")
    if query:
        info = data.get(query)
        if not info:
            return await event.edit(f"**֍ ❌ The Crypto `{query}` Was Not Found.**")
        text = (f"🪙 **{query.upper()}**\n\n• Price: **{_cmoney(info['rial'])}**\n• USD: **{_cusd(info['usd'])}**\n"
                f"• High: {_cmoney(info['high'])}\n• Low: {_cmoney(info['low'])}\n"
                f"• Change: {_arrow(info['pct'])} {info['pct']:+.2f}%\n\n🔗 {info['source']}")
    else:
        lines = [f"• **{sym.upper()}**: {_cmoney(info['rial'])} · {_cusd(info['usd'])} {_arrow(info['pct'])} {abs(info['pct']):.2f}%"
                 for sym, info in ((s, data[s]) for s in symbols if s in data)]
        source = next(iter(data.values()))["source"] if data else "-"
        text = "\n".join(["🪙 **Best Crypto Prices**", ""] + lines + ["", f"🔗 {source}"])
    await event.edit(text, link_preview=False)


@client.Command(command=r"SCryptoCalc\s+([\d.,\u06f0-\u06f9]+)\s+([A-Za-z0-9]{2,10})")
async def crypto_calc(event):
    amount = _num(event.pattern_match.group(1))
    sym = event.pattern_match.group(2).lower()
    if not amount or amount <= 0:
        return await event.edit("**֍ ❌ Invalid Amount.**")
    try:
        info = (await asyncio.to_thread(fetch_crypto, [sym])).get(sym)
    except Exception:
        return await event.edit("**֍ ❌ Could Not Fetch Crypto Prices. Try Again Shortly.**")
    if not info:
        return await event.edit(f"**֍ ❌ The Crypto `{sym}` Was Not Found.**")
    usd = f"{amount * info['usd']:,.2f}$" if info["usd"] else "-"
    rial = _cmoney(amount * info["rial"]) if info["rial"] else "-"
    await event.edit(f"🧮 **Crypto Calculator**\n\n🪙 {amount:g} {sym.upper()}\n💵 **{usd}**\n💰 **{rial}**\n\n🔗 {info['source']}")
