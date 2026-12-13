from __future__ import annotations

from html import escape
from urllib.parse import quote
import requests

from telethon import Button
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Torob"
__INFO__ = {
    "Help": "Search Torob products and show prices and direct product links.",
    "Help_fa": "جستجوی کالا در ترب همراه با قیمت و لینک مستقیم محصول.",
    "Commands": {
        "{CMD}STorob <Query>": {
            "Help": "Search products on Torob.",
            "Help_fa": "جستجوی کالا در ترب.",
            "Input": {"<Query>": {"en": "Product name or model", "fa": "نام یا مدل کالا"}},
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

API_URL = "https://api.torob.com/v4/base-product/search/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; TNTSelf/1.0; +https://github.com/iMaBoLi/TNTSelf)",
    "Accept": "application/json",
}


def search_torob(query: str, limit: int = 8) -> dict:
    """Use Torob's live JSON search endpoint instead of scraping its HTML page."""
    response = requests.get(
        API_URL,
        params={"q": query, "page": 0, "size": max(1, min(int(limit), 20)), "source": "torob_search"},
        headers=HEADERS,
        timeout=(8, 20),
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Torob returned an unexpected response.")
    return payload


def _language(event):
    account = getattr(event.client, "user", None) or event.client
    db = getattr(account, "DB", None) or getattr(event.client, "DB", None)
    return get_language("self", account_db=db, global_db=client.DB)


def _field(item, *names):
    for name in names:
        value = item.get(name)
        if value not in (None, ""):
            return value
    return None


def _price(value, language):
    if value in (None, "", 0, "0"):
        return "قیمت نامشخص" if language == "fa" else "Price unavailable"
    try:
        amount = int(float(str(value).replace(",", "")))
        rendered = f"{amount:,}"
        return f"{rendered} تومان" if language == "fa" else f"{rendered} Toman"
    except (TypeError, ValueError):
        return str(value)


def _format_results(payload, query, language):
    products = payload.get("results") or []
    if not products:
        return ("🔎 برای «{}» کالایی پیدا نشد.".format(escape(query))
                if language == "fa" else "🔎 No products found for “{}”.".format(escape(query))), None

    lines = [
        f"🛍 **نتایج ترب برای «{escape(query)}»**" if language == "fa"
        else f"🛍 **Torob results for “{escape(query)}”**",
        "",
    ]
    buttons = []
    for index, item in enumerate(products[:8], 1):
        if not isinstance(item, dict):
            continue
        title = str(_field(item, "name", "title", "product_name") or ("کالای بدون نام" if language == "fa" else "Unnamed product"))
        price = _price(_field(item, "price", "price_toman", "price_text"), language)
        shop = _field(item, "shop_text", "shop_name", "shop")
        url = _field(item, "web_client_absolute_url", "page_url", "url")
        if url and str(url).startswith("/"):
            url = "https://torob.com" + str(url)
        if not url:
            prk = _field(item, "prk")
            if prk:
                url = "https://torob.com/p/" + quote(str(prk)) + "/"
        lines.append(f"**{index}. {escape(title)}**")
        lines.append(f"   💰 {escape(price)}")
        if shop:
            lines.append(f"   🏪 {escape(str(shop))}")
        if url and str(url).startswith(("https://torob.com/", "https://www.torob.com/")):
            buttons.append([Button.url(f"🔗 {index} · {title[:32]}", str(url))])
        lines.append("")
    count = payload.get("count")
    if count is not None:
        lines.append(("📦 تعداد کل: " if language == "fa" else "📦 Total matches: ") + f"{count}")
    return "\n".join(lines)[:3900], buttons or None


@client.Command(command=r"STorob (.+)")
async def torobsearch(event):
    language = _language(event)
    query = (event.pattern_match.group(1) or "").strip()[:100]
    if not query:
        return await event.edit("نام کالا را بعد از دستور وارد کن." if language == "fa" else "Enter a product name after the command.")
    await event.edit("⏳ در حال جستجو در ترب..." if language == "fa" else "⏳ Searching Torob...")
    try:
        payload = await __import__("asyncio").to_thread(search_torob, query)
        message, buttons = _format_results(payload, query, language)
        await event.edit(message, buttons=buttons)
    except requests.Timeout:
        await event.edit("⏱️ پاسخ ترب بیش از حد طول کشید؛ کمی بعد دوباره امتحان کن." if language == "fa" else "⏱️ Torob timed out. Please try again shortly.")
    except requests.RequestException as exc:
        client.LOGS.warning("Torob request failed: %s", exc)
        await event.edit("❌ ارتباط با ترب برقرار نشد؛ بعداً دوباره تلاش کن." if language == "fa" else "❌ Could not connect to Torob. Please try again later.")
    except (ValueError, TypeError, KeyError) as exc:
        client.LOGS.warning("Torob response could not be parsed: %s", exc)
        await event.edit("❌ پاسخ ترب قابل پردازش نبود." if language == "fa" else "❌ Torob returned an invalid response.")
