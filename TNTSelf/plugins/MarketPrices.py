from __future__ import annotations

import asyncio
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

from TNTSelf import client

__NAME__ = "Market Prices"
SOURCES = {
    "gold": ("https://www.tgju.org/gold-chart", "Gold"),
    "coin": ("https://www.tgju.org/coin", "Coins"),
    "currency": ("https://www.tgju.org/currency", "Currencies"),
}
_CACHE = {}
_CACHE_AT = 0.0
_CACHE_TTL = 60
_HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36"}

__INFO__ = {
    "Help": "Combined Iranian gold, coin and currency market quotes from TGJU.",
    "Help_fa": "نمایش یکپارچه نرخ بازار طلا، سکه و ارز از منبع TGJU.",
    "Commands": {
        "{CMD}SMarket": {"Help": "Show gold, coin and currency prices.", "Help_fa": "نمایش قیمت طلا، سکه و ارز."},
        "{CMD}SGold": {"Help": "Show gold market prices.", "Help_fa": "نمایش قیمت طلا."},
        "{CMD}SCoin": {"Help": "Show coin market prices.", "Help_fa": "نمایش قیمت سکه."},
    },
}
client.HELP.update({__NAME__: __INFO__})

def _fetch_page(url):
    response = requests.get(url, headers=_HEADERS, timeout=(7, 18))
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    rows = []
    for row in soup.select("tr[data-market-nameslug]"):
        slug = row.get("data-market-nameslug", "").replace("price_", "")
        name_node = row.find("th")
        price_node = row.select_one("td.nf")
        if not name_node or not price_node:
            continue
        name = name_node.get_text(" ", strip=True)
        raw = price_node.get_text(" ", strip=True)
        digits = re.sub(r"[^\d]", "", raw)
        if not digits:
            continue
        try:
            value = int(digits)
        except ValueError:
            continue
        rows.append({"slug": slug, "name": name, "price": value, "raw": raw})
    return rows

def fetch_market_data(force=False):
    global _CACHE, _CACHE_AT
    if not force and _CACHE and time.monotonic() - _CACHE_AT < _CACHE_TTL:
        return _CACHE
    result = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {key: pool.submit(_fetch_page, value[0]) for key, value in SOURCES.items()}
        for key, future in futures.items():
            try:
                result[key] = future.result()
            except requests.RequestException:
                result[key] = []
                client.LOGS.warning("TGJU %s request failed", key, exc_info=True)
    _CACHE, _CACHE_AT = result, time.monotonic()
    return result

def _fa(event):
    try:
        from TNTSelf.functions.i18n import get_language
        account = getattr(event.client, "user", None) or event.client
        db = getattr(account, "DB", None) or getattr(event.client, "DB", None)
        return get_language("self", account_db=db, global_db=client.DB) == "fa"
    except Exception:
        return False

def _render(rows, fa, mode):
    names = {"gold": ("🥇 طلا", "🥇 Gold"), "coin": ("🪙 سکه", "🪙 Coins"), "currency": ("💱 ارز", "💱 Currencies")}
    sections = ["📈 **قیمت‌های بازار ایران · TGJU**" if fa else "📈 **Iran Market Prices · TGJU**"]
    selected = ["gold", "coin", "currency"] if mode == "market" else [mode]
    for key in selected:
        title = names[key][0 if fa else 1]
        values = rows.get(key) or []
        if key == "currency" and not values:
            continue
        sections.extend(["", f"**{title}**"])
        if not values:
            sections.append("داده‌ای دریافت نشد." if fa else "No data received.")
            continue
        for item in values[:16]:
            rial = f"{item['price']:,}"
            toman = f"{item['price'] // 10:,}"
            price = f"{rial} ریال · {toman} تومان" if fa else f"{rial} IRR · {toman} Toman"
            sections.append(f"• **{item['name']}**: {price}")
    sections.extend(["", ("🕒 زمان دریافت: " if fa else "🕒 Retrieved: ") + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                     "🔗 https://www.tgju.org"])
    return "\n".join(sections)[:3900]

@client.Command(command=r"S(Market|Gold|Coin)")
async def market_prices(event):
    mode = event.pattern_match.group(1).lower()
    mode = {"gold": "gold", "coin": "coin", "market": "market"}[mode]
    fa = _fa(event)
    await event.edit("⏳ در حال دریافت نرخ بازار..." if fa else "⏳ Fetching market prices...")
    try:
        rows = await asyncio.to_thread(fetch_market_data)
        selected = ("gold", "coin", "currency") if mode == "market" else (mode,)
        if not any(rows.get(key) for key in selected):
            return await event.edit("❌ دریافت قیمت از TGJU ناموفق بود؛ کمی بعد دوباره تلاش کن." if fa else "❌ TGJU did not return prices. Try again later.")
        await event.edit(_render(rows, fa, mode), link_preview=False)
    except Exception as exc:
        client.LOGS.exception("Market prices failed")
        await event.edit(("❌ خطا در دریافت قیمت‌ها: " if fa else "❌ Market price error: ") + str(exc)[:180])
