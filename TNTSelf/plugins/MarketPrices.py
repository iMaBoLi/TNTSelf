"""Market Prices — gold, coin, silver, currency and crypto quotes from TGJU.

Combines the former GoldPrice and CoinPrice plugins (SGold / SCoin) and adds a
market dashboard, gold-fund list, price changes, gold & coin calculators, a
bubble (حباب) estimate and stale-cache fallback when TGJU is unreachable.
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

# slug -> (emoji, English, Persian)
GOLD_ITEMS = [
    ("geram18", "🥇", "18K gold (gram)", "طلای ۱۸ عیار (گرم)"),
    ("geram24", "🥇", "24K gold (gram)", "طلای ۲۴ عیار (گرم)"),
    ("mesghal", "⚖️", "Mesghal", "مثقال طلا"),
    ("gold_futures", "🔥", "Melted gold (cash)", "آبشده نقدی"),
    ("gold_mini_size", "♻️", "Used gold (gram)", "طلای دست دوم"),
    ("silver_999", "🥈", "Silver 999 (gram)", "نقره ۹۹۹ (گرم)"),
    ("silver_925", "🥈", "Silver 925 (gram)", "نقره ۹۲۵ (گرم)"),
]
COIN_ITEMS = [
    ("retail_sekee", "🪙", "Emami coin", "سکه امامی"),
    ("retail_sekeb", "🪙", "Bahar Azadi coin", "سکه بهار آزادی"),
    ("retail_nim", "🪙", "Half coin", "نیم سکه"),
    ("retail_rob", "🪙", "Quarter coin", "ربع سکه"),
    ("retail_gerami", "🪙", "Gram coin", "سکه گرمی"),
]
BUBBLES = {"retail_sekee": "coin_blubber", "retail_sekeb": "sekeb_blubber", "retail_nim": "nim_blubber",
           "retail_rob": "rob_blubber", "retail_gerami": "gerami_blubber"}
CURRENCY_ITEMS = [("dollar_rl", "💵", "US Dollar", "دلار"), ("eur", "💶", "Euro", "یورو"),
                  ("gbp", "💷", "Pound", "پوند"), ("aed", "🇦🇪", "Dirham", "درهم"), ("try", "🇹🇷", "Lira", "لیر")]
WORLD_ITEMS = [("ons", "🌍", "Gold ounce (USD)", "انس طلا (دلار)"), ("silver", "🌍", "Silver ounce (USD)", "انس نقره (دلار)"),
               ("crypto-bitcoin", "₿", "Bitcoin (USD)", "بیت‌کوین (دلار)")]
COIN_ALIASES = {"emami": "retail_sekee", "امامی": "retail_sekee", "تمام": "retail_sekee", "bahar": "retail_sekeb", "بهار": "retail_sekeb",
                "nim": "retail_nim", "نیم": "retail_nim", "rob": "retail_rob", "ربع": "retail_rob",
                "geram": "retail_gerami", "gerami": "retail_gerami", "گرمی": "retail_gerami"}

__INFO__ = {
    "Help": "Iranian gold, coin, silver, currency and crypto market from TGJU, with changes, bubbles and calculators.",
    "Help_fa": "بازار طلا، سکه، نقره، ارز و کریپتو از TGJU همراه با تغییرات، حباب و ماشین‌حساب.",
    "Commands": {
        "{CMD}SMarket": {"Help": "Market dashboard: gold, coin, dollar, euro, world ounce and Bitcoin.", "Help_fa": "داشبورد بازار: طلا، سکه، دلار، یورو، انس جهانی و بیت‌کوین."},
        "{CMD}SGold": {"Help": "Gold & silver prices with daily change.", "Help_fa": "قیمت طلا و نقره همراه با تغییر روزانه."},
        "{CMD}SCoin": {"Help": "Coin prices with bubble estimate.", "Help_fa": "قیمت سکه‌ها همراه با حباب."},
        "{CMD}SGoldFunds": {"Help": "Gold ETF funds list (IME).", "Help_fa": "فهرست صندوق‌های طلا."},
        "{CMD}SGoldCalc <Grams> [Carat]": {"Help": "Value of gold by gram and carat (default 18).", "Help_fa": "محاسبه ارزش طلا بر اساس گرم و عیار (پیش‌فرض ۱۸).",
                                           "Input": {"<Grams>": {"en": "Weight in grams", "fa": "وزن به گرم"}, "[Carat]": {"en": "Carat 1-24", "fa": "عیار ۱ تا ۲۴"}}},
        "{CMD}SCoinCalc <Count> <Type>": {"Help": "Value of coins. Types: emami, bahar, nim, rob, geram.", "Help_fa": "محاسبه ارزش سکه. انواع: emami, bahar, nim, rob, geram.",
                                          "Input": {"<Count>": {"en": "Number of coins", "fa": "تعداد"}, "<Type>": {"en": "Coin type", "fa": "نوع سکه"}}},
    },
}
client.HELP.update({__NAME__: __INFO__})

_CACHE: dict = {}
_CACHE_AT = 0.0
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫٬", "01234567890123456789.,")


def _fa(event):
    try:
        from TNTSelf.functions.i18n import get_language
        account = getattr(event.client, "user", None) or event.client
        db = getattr(account, "DB", None) or getattr(event.client, "DB", None)
        return get_language("self", account_db=db, global_db=client.DB) == "fa"
    except Exception:
        return False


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


def _fmt(row, fa, usd=False):
    value = row["price"]
    text = f"{value:,.2f}$" if usd else _toman(value) + (" تومان" if fa else " T")
    arrow = "🟢▲" if row["change"] > 0 else "🔴▼" if row["change"] < 0 else "⚪️"
    pct = f" {arrow} {abs(row['pct']):.2f}%" if row["change"] else f" {arrow}"
    return text + pct


def _lines(data, items, fa, usd=False):
    out = []
    for slug, emoji, en, fa_name in items:
        row = data.get(slug)
        if row:
            out.append(f"{emoji} **{fa_name if fa else en}**: {_fmt(row, fa, usd)}")
    return out


def _stamp(fa):
    now = datetime.now(TEHRAN).strftime("%Y-%m-%d %H:%M")
    return ("🕒 " + ("زمان (تهران): " if fa else "Tehran time: ") + now + "\n🔗 tgju.org")


def render_gold(data, fa):
    out = ["🥇 **" + ("قیمت طلا و نقره" if fa else "Gold & Silver") + "**", ""] + _lines(data, GOLD_ITEMS, fa)
    world = _lines(data, WORLD_ITEMS[:2], fa, usd=True)
    if world:
        out += ["", "**" + ("بازار جهانی" if fa else "World market") + "**"] + world
    b = data.get("gold_17_transfer")
    if b:
        out += ["", ("📌 حباب آبشده: " if fa else "📌 Melted-gold bubble: ") + _toman(b["price"]) + (" تومان" if fa else " T")]
    return "\n".join(out + ["", _stamp(fa)])


def render_coin(data, fa):
    out = ["🪙 **" + ("قیمت سکه" if fa else "Coin prices") + "**", ""]
    for slug, emoji, en, fa_name in COIN_ITEMS:
        row = data.get(slug)
        if not row:
            continue
        line = f"{emoji} **{fa_name if fa else en}**: {_fmt(row, fa)}"
        bubble = data.get(BUBBLES.get(slug, ""))
        if bubble:
            line += f"\n   💨 {'حباب' if fa else 'Bubble'}: {_toman(bubble['price'])}"
        out.append(line)
    old = _lines(data, [("sekee_down", "📜", "Emami (pre-86)", "تمام سکه (قبل ۸۶)"), ("nim_down", "📜", "Half (pre-86)", "نیم سکه (قبل ۸۶)"),
                        ("rob_down", "📜", "Quarter (pre-86)", "ربع سکه (قبل ۸۶)")], fa)
    if old:
        out += ["", "**" + ("سکه‌های قدیمی" if fa else "Older coins") + "**"] + old
    return "\n".join(out + ["", _stamp(fa)])


def render_market(data, fa):
    out = ["📈 **" + ("داشبورد بازار ایران" if fa else "Iran Market Dashboard") + "**", ""]
    for title_en, title_fa, items, usd in (("Currency", "ارز", CURRENCY_ITEMS, False), ("Gold", "طلا", GOLD_ITEMS[:3], False),
                                          ("Coin", "سکه", COIN_ITEMS[:3], False), ("World", "جهانی", WORLD_ITEMS, True)):
        lines = _lines(data, items, fa, usd)
        if lines:
            out += ["**" + (title_fa if fa else title_en) + "**"] + lines + [""]
    return "\n".join(out + [_stamp(fa)])[:3900]


def render_funds(data, fa):
    funds = [r for r in data.values() if r["slug"].startswith("ime_fund_")]
    out = ["🏦 **" + ("صندوق‌های طلا" if fa else "Gold funds") + f"** ({len(funds)})", ""]
    for r in sorted(funds, key=lambda x: -x["price"])[:30]:
        out.append(f"• {r['name'].replace('صندوق طلای', '').strip() or r['name']}: {r['price']:,} " + ("ریال" if fa else "IRR"))
    return "\n".join(out + ["", _stamp(fa)])[:3900]


async def _run(event, render, **kw):
    fa = _fa(event)
    await event.edit("⏳ در حال دریافت نرخ بازار..." if fa else "⏳ Fetching market prices...")
    try:
        data = await asyncio.to_thread(fetch_market_data)
        await event.edit(render(data, fa, **kw) if kw else render(data, fa), link_preview=False)
    except Exception as exc:
        client.LOGS.warning("Market prices failed: %s", exc)
        await event.edit("❌ دریافت قیمت از TGJU ناموفق بود؛ کمی بعد دوباره تلاش کن." if fa else "❌ Could not reach TGJU. Try again shortly.")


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


@client.Command(command=r"SGoldCalc\s+([\d.,۰-۹]+)(?:\s+(\d{1,2}))?")
async def gold_calc(event):
    fa = _fa(event)
    grams = _num(event.pattern_match.group(1))
    carat = int(event.pattern_match.group(2) or 18)
    if not grams or grams <= 0 or not 1 <= carat <= 24:
        return await event.edit("❌ وزن یا عیار نامعتبر است." if fa else "❌ Invalid weight or carat.")
    try:
        data = await asyncio.to_thread(fetch_market_data)
        base = (data.get("geram24") or {}).get("price") or ((data.get("geram18") or {}).get("price", 0) * 24 / 18)
        if not base:
            raise RuntimeError("no price")
        total = base * carat / 24 * grams
        text = (f"🧮 **{'محاسبه طلا' if fa else 'Gold calculator'}**\n\n⚖️ {grams:g} g · {carat}K\n"
                f"💰 **{_toman(total)}** {'تومان' if fa else 'Toman'}\n\n_{'بر پایه قیمت لحظه‌ای بازار؛ بدون اجرت و مالیات' if fa else 'Spot price only; excludes making fee and VAT'}_")
        await event.edit(text)
    except Exception:
        await event.edit("❌ دریافت قیمت ناموفق بود." if fa else "❌ Could not fetch prices.")


@client.Command(command=r"SCoinCalc\s+(\d+)\s+(\S+)")
async def coin_calc(event):
    fa = _fa(event)
    count = int(event.pattern_match.group(1))
    slug = COIN_ALIASES.get(event.pattern_match.group(2).lower())
    if not slug or not 0 < count <= 100000:
        return await event.edit("❌ نوع یا تعداد نامعتبر؛ emami / bahar / nim / rob / geram" if fa else "❌ Invalid type or count; use emami / bahar / nim / rob / geram")
    try:
        data = await asyncio.to_thread(fetch_market_data)
        row = data[slug]
        label = next(i[3 if fa else 2] for i in COIN_ITEMS if i[0] == slug)
        await event.edit(f"🧮 **{'محاسبه سکه' if fa else 'Coin calculator'}**\n\n🪙 {count} × {label}\n"
                         f"💰 **{_toman(row['price'] * count)}** {'تومان' if fa else 'Toman'}")
    except Exception:
        await event.edit("❌ دریافت قیمت ناموفق بود." if fa else "❌ Could not fetch prices.")
