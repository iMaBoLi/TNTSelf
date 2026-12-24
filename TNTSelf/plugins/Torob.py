from __future__ import annotations

import asyncio
from html import escape
from urllib.parse import urljoin, urlparse

import requests
from TNTSelf.functions import httpclient
from pyrogram.types import LinkPreviewOptions
from TNTSelf.compat import Button

from TNTSelf import client

__NAME__ = "Torob"
__INFO__ = {
    "Help": "Search Torob Products With Photos, Prices, Seller Details And Direct Links.",
    "Commands": {
        "{CMD}STorob <Query>": {
            "Help": "Search Products On Torob.",
            "Input": {"<Query>": "Product Name Or Model"},
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

API_URL = "https://api.torob.com/v4/base-product/search/"
DETAILS_URL = "https://api.torob.com/v4/base-product/details/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8",
}


def search_torob(query: str, limit: int = 8) -> dict:
    response = httpclient.get(
        API_URL,
        params={
            "q": query,
            "page": 0,
            "size": max(1, min(int(limit), 20)),
            "sort": "popularity",
            "source": "next",
        },
        headers=HEADERS,
        timeout=(8, 20),
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Torob Returned An Unexpected Response.")
    return payload



def _field(item, *names):
    for name in names:
        value = item.get(name)
        if value not in (None, ""):
            return value
    return None


def _price(item):
    value = _field(item, "price", "price_toman")
    if value in (None, "", 0, "0"):
        text = _field(item, "price_text", "price_prefix")
        if text:
            return str(text)
        return "Price Unavailable"
    try:
        amount = int(float(str(value).replace(",", "")))
        rendered = f"{amount:,}"
        return f"{rendered} Toman"
    except (TypeError, ValueError):
        return str(value)


def _product_name(item):
    names = (("name2", "name1", "name", "title"))
    return str(_field(item, *names) or ("Unnamed Product"))


def _product_url(item):
    path = _field(item, "web_client_absolute_url", "page_url", "url")
    if path:
        url = urljoin("https://torob.com/", str(path))
        if urlparse(url).netloc.lower() in {"torob.com", "www.torob.com"}:
            return url
    product_id = _field(item, "random_key", "prk")
    return f"https://torob.com/p/{product_id}/" if product_id else None


def _image_url(item):
    value = _field(item, "image_url", "image")
    if isinstance(value, str) and value.startswith("https://"):
        return value
    media = item.get("media_urls")
    if isinstance(media, str) and media.startswith("https://"):
        return media
    if isinstance(media, (list, tuple)):
        for entry in media:
            if isinstance(entry, str) and entry.startswith("https://"):
                return entry
            if isinstance(entry, dict):
                candidate = _field(entry, "image_url", "url", "src")
                if candidate and str(candidate).startswith("https://"):
                    return str(candidate)
    return None


def _product_details(item):
    product_id = _field(item, "random_key", "prk")
    if not product_id:
        return {}
    try:
        response = httpclient.get(DETAILS_URL, params={"prk": product_id}, headers=HEADERS, timeout=(5, 12))
        response.raise_for_status()
        data = response.json()
        return data if isinstance(data, dict) else {}
    except (requests.RequestException, ValueError):
        return {}


def _specs(details):
    specs = details.get("key_specs") or details.get("structural_specs") or []
    out = []
    if isinstance(specs, dict):
        out = list(specs.items())
    elif isinstance(specs, list):
        for spec in specs:
            if isinstance(spec, dict):
                key = spec.get("title") or spec.get("name") or spec.get("key") or spec.get("label")
                val = spec.get("value") or spec.get("text") or spec.get("value_text")
                if key and val:
                    out.append((key, val))
            elif isinstance(spec, str):
                out.append((None, spec))
    return out


def _caption(item, index, details=None, url=None, image=None, max_specs=4):
    details = details if isinstance(details, dict) else {}
    title = escape(_product_name(item))
    lines = [f"<b>{index}. {title}</b>"]
    fa_name, en_name = _field(item, "name1"), _field(item, "name2")
    if fa_name and en_name and str(fa_name).strip() != str(en_name).strip():
        lines.append("🇮🇷 " + escape(str(fa_name)))
    lines.append("💰 " + escape(_price(item)))
    shop = _field(item, "shop_text", "shop_name", "shop")
    if shop:
        lines.append("🏪 " + escape(str(shop)))
    stock = _field(item, "stock_status")
    availability = details.get("availability")
    if availability is not None:
        lines.append("🟢 In Stock" if availability else "🔴 Out Of Stock")
    elif stock:
        lines.append("📦 " + escape(str(stock)))
    city = _field(item, "delivery_city_name")
    if city:
        lines.append("🚚 " + escape(str(city)))
    if item.get("is_authentic") or details.get("is_authentic"):
        lines.append("🛡 Authenticity Verified")
    crumbs = details.get("breadcrumbs")
    if isinstance(crumbs, list):
        names = [str(x.get("title") or x.get("name")) for x in crumbs
                 if isinstance(x, dict) and (x.get("title") or x.get("name"))]
        if names:
            lines.append("🗂 " + escape(" › ".join(names[-3:])))
    for key, val in _specs(details)[:max_specs]:
        lines.append("• " + escape(f"{key}: {val}" if key else str(val)))
    badges = item.get("badges")
    if isinstance(badges, list):
        labels = [str(x.get("text") or x.get("title")) for x in badges
                  if isinstance(x, dict) and (x.get("text") or x.get("title"))]
        if labels:
            lines.append("🏷 " + escape(", ".join(labels[:3])))
    links = []
    if image:
        links.append(f'<a href="{escape(image, quote=True)}">🖼 Photo</a>')
    if url:
        links.append(f'<a href="{escape(url, quote=True)}">🔗 Torob</a>')
    if links:
        lines.append(" · ".join(links))
    return "\n".join(lines)


def _results(payload):
    products = payload.get("results") or []
    # Sponsored cards are not mixed into ordinary organic search results.
    return [item for item in products if isinstance(item, dict) and not item.get("is_adv")]


def _build_message(header, cards):
    """Join product cards into one message, shrinking until it fits Telegram's limit."""
    for max_specs in (4, 3, 2, 1, 0):
        text = header + "\n\n" + "\n\n".join(card(max_specs) for card in cards)
        if len(text) <= 4096:
            return text
    while len(cards) > 1:
        cards = cards[:-1]
        text = header + "\n\n" + "\n\n".join(card(0) for card in cards)
        if len(text) <= 4096:
            return text
    return (header + "\n\n" + cards[0](0))[:4096]


@client.Command(command=r"STorob (.+)")
async def torobsearch(event):
    query = (event.pattern_match.group(1) or "").strip()[:100]
    if not query:
        return await event.edit("**֍ Enter A Product Name After The Command.**")

    await event.edit("**֍ ⏳ Searching Torob...**")
    try:
        payload = await asyncio.to_thread(search_torob, query)
        products = _results(payload)[:8]
        if not products:
            return await event.edit(f"**֍ 🔎 No Products Found For “{escape(query)}”.**")

        details_list = await asyncio.gather(
            *(asyncio.to_thread(_product_details, item) for item in products)
        )

        count = payload.get("count", len(products))
        corrected = (payload.get("spellcheck") or {}).get("corrected_query")
        header = f"<b>🛍 Torob Search Results</b>\n🔎 {escape(query)}"
        if corrected and str(corrected).casefold() != query.casefold():
            header += "\n💡 Did You Mean: " + escape(str(corrected))
        header += f"\n📦 Total Matches: {count}"

        cards, buttons, first_image = [], [], None
        for index, (item, details) in enumerate(zip(products, details_list), 1):
            url = _product_url(item)
            image = _image_url(item)
            first_image = first_image or image
            cards.append(
                lambda max_specs, item=item, index=index, details=details, url=url, image=image:
                _caption(item, index, details, url, image, max_specs)
            )
            if url:
                buttons.append([Button.url(f"{index}. {_product_name(item)[:40]}", url)])

        text = _build_message(header, cards)
        extra = {}
        if first_image:
            extra["link_preview_options"] = LinkPreviewOptions(
                url=first_image, show_above_text=True, prefer_large_media=True
            )
        await event.edit(text, buttons=buttons or None, parse_mode="html", **extra)

    except requests.Timeout:
        await event.edit("**֍ ⏱️ Torob Timed Out. Please Try Again Shortly.**")
    except requests.RequestException as exc:
        client.LOGS.warning("Torob request failed: %s", exc)
        await event.edit("**֍ ❌ Could Not Connect To Torob. Please Try Again Later.**")
    except (ValueError, TypeError, KeyError) as exc:
        client.LOGS.warning("Torob response could not be parsed: %s", exc)
        await event.edit("**֍ ❌ Torob Returned An Invalid Response.**")
