from __future__ import annotations

import asyncio
from html import escape
from io import BytesIO
from urllib.parse import urljoin, urlparse

import requests
from telethon import Button

from TNTSelf import client

__NAME__ = "Torob"
__INFO__ = {
    "Help": "Search Torob products with photos, prices, seller details and direct links.",
    "Commands": {
        "{CMD}STorob <Query>": {
            "Help": "Search products on Torob.",
            "Input": {"<Query>": "Product name or model"},
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

API_URL = "https://api.torob.com/v4/base-product/search/"
DETAILS_URL = "https://api.torob.com/v4/base-product/details/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; TNTSelf/1.0; +https://github.com/iMaBoLi/TNTSelf)",
    "Accept": "application/json",
}


def search_torob(query: str, limit: int = 8) -> dict:
    response = requests.get(
        API_URL,
        params={
            "q": query,
            "page": 0,
            "size": max(1, min(int(limit), 20)),
            "sort": "popularity",
            "source": "torob_search",
        },
        headers=HEADERS,
        timeout=(8, 20),
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Torob returned an unexpected response.")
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
        return "Price unavailable"
    try:
        amount = int(float(str(value).replace(",", "")))
        rendered = f"{amount:,}"
        return f"{rendered} Toman"
    except (TypeError, ValueError):
        return str(value)


def _product_name(item):
    names = (("name2", "name1", "name", "title"))
    return str(_field(item, *names) or ("Unnamed product"))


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
        response = requests.get(DETAILS_URL, params={"prk": product_id}, headers=HEADERS, timeout=(5, 12))
        response.raise_for_status()
        data = response.json()
        return data if isinstance(data, dict) else {}
    except (requests.RequestException, ValueError):
        return {}


def _download_image(url):
    if not url:
        return None
    try:
        response = requests.get(url, headers=HEADERS, timeout=(5, 12))
        response.raise_for_status()
        if not response.headers.get("Content-Type", "").lower().startswith("image/"):
            return None
        if len(response.content) > 8 * 1024 * 1024:
            return None
        return response.content
    except requests.RequestException:
        return None


def _caption(item, index, details=None):
    title = escape(_product_name(item))
    lines = [f"<b>{index}. {title}</b>", ""]
    fa_name = _field(item, "name1")
    en_name = _field(item, "name2")
    if fa_name and en_name and str(fa_name).strip() != str(en_name).strip():
        secondary = fa_name
        label = "🇮🇷 Persian name: "
        lines.append(label + escape(str(secondary)))
    lines.append(("💰 Price: ") + escape(_price(item)))
    shop = _field(item, "shop_text", "shop_name", "shop")
    if shop:
        lines.append(("🏪 Seller: ") + escape(str(shop)))
    stock = _field(item, "stock_status")
    if stock:
        lines.append(("📦 Availability: ") + escape(str(stock)))
    city = _field(item, "delivery_city_name")
    if city:
        lines.append(("🚚 Ships from: ") + escape(str(city)))
    details = details if isinstance(details, dict) else {}
    availability = details.get("availability")
    if availability is not None:
        label = ("🟢 In stock") if availability else ("🔴 Out of stock")
        lines.append(label)
    if item.get("is_authentic") or details.get("is_authentic"):
        lines.append("🛡 Authenticity verified")
    specs = details.get("key_specs") or details.get("structural_specs") or []
    spec_items = []
    if isinstance(specs, dict):
        spec_items = list(specs.items())
    elif isinstance(specs, list):
        for spec in specs:
            if isinstance(spec, dict):
                key = spec.get("title") or spec.get("name") or spec.get("key") or spec.get("label")
                val = spec.get("value") or spec.get("text") or spec.get("value_text")
                if key and val:
                    spec_items.append((key, val))
            elif isinstance(spec, str):
                spec_items.append((None, spec))
    if spec_items:
        lines.append("📋 " + ("Key specifications:"))
        for key, val in spec_items[:4]:
            pair = f"{key}: {val}" if key else str(val)
            lines.append("• " + escape(pair))
    breadcrumbs = details.get("breadcrumbs")
    if isinstance(breadcrumbs, list):
        crumb_names = [str(x.get("title") or x.get("name")) for x in breadcrumbs if isinstance(x, dict) and (x.get("title") or x.get("name"))]
        if crumb_names:
            lines.append(("🗂 Category: ") + escape(" › ".join(crumb_names[-3:])))
    badges = item.get("badges")
    if isinstance(badges, list):
        labels = [str(x.get("text") or x.get("title")) for x in badges if isinstance(x, dict) and (x.get("text") or x.get("title"))]
        if labels:
            lines.append(("🏷 Highlights: ") + escape(", ".join(labels[:3])))
    return "\n".join(lines)[:1000]


def _results(payload):
    products = payload.get("results") or []
    # Sponsored cards are not mixed into ordinary organic search results.
    return [item for item in products if isinstance(item, dict) and not item.get("is_adv")]


@client.Command(command=r"STorob (.+)")
async def torobsearch(event):
    query = (event.pattern_match.group(1) or "").strip()[:100]
    if not query:
        return await event.edit("Enter a product name after the command.")

    await event.edit("⏳ Searching Torob...")
    try:
        payload = await asyncio.to_thread(search_torob, query)
        products = _results(payload)[:8]
        if not products:
            return await event.edit(
                f"🔎 No products found for “{escape(query)}”."
            )

        count = payload.get("count", len(products))
        corrected = (payload.get("spellcheck") or {}).get("corrected_query")
        title = "🛍 Torob search results"
        summary = f"<b>{title}</b>\n🔎 {escape(query)}"
        if corrected and str(corrected).casefold() != query.casefold():
            summary += ("\n💡 Did you mean: ") + escape(str(corrected))
        summary += (f"\n📦 Total matches: {count}")
        await event.edit(summary, parse_mode="html")

        image_urls = [_image_url(item) for item in products]
        images, details_list = await asyncio.gather(
            asyncio.gather(*(asyncio.to_thread(_download_image, url) for url in image_urls)),
            asyncio.gather(*(asyncio.to_thread(_product_details, item) for item in products)),
        )

        for index, (item, image_data, details) in enumerate(zip(products, images, details_list), 1):
            caption = _caption(item, index, details)
            url = _product_url(item)
            buttons = [[Button.url("🔗 View on Torob", url)]] if url else None
            try:
                if image_data:
                    image_file = BytesIO(image_data)
                    image_file.name = f"torob-product-{index}.jpg"
                    await event.client.send_file(
                        event.chat_id,
                        image_file,
                        caption=caption,
                        buttons=buttons,
                        parse_mode="html",
                    )
                else:
                    await event.client.send_message(
                        event.chat_id,
                        caption,
                        buttons=buttons,
                        parse_mode="html",
                        link_preview=False,
                    )
            except Exception:
                client.LOGS.exception("Could not send Torob product card %s", index)
                await event.client.send_message(
                    event.chat_id,
                    caption,
                    buttons=buttons,
                    parse_mode="html",
                    link_preview=False,
                )

    except requests.Timeout:
        await event.edit("⏱️ Torob timed out. Please try again shortly.")
    except requests.RequestException as exc:
        client.LOGS.warning("Torob request failed: %s", exc)
        await event.edit("❌ Could not connect to Torob. Please try again later.")
    except (ValueError, TypeError, KeyError) as exc:
        client.LOGS.warning("Torob response could not be parsed: %s", exc)
        await event.edit("❌ Torob returned an invalid response.")
