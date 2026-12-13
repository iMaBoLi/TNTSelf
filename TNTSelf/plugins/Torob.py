from __future__ import annotations

import asyncio
from html import escape
from io import BytesIO
from urllib.parse import urljoin, urlparse

import requests
from telethon import Button

from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Torob"
__INFO__ = {
    "Help": "Search Torob products with photos, prices, seller details and direct links.",
    "Help_fa": "جستجوی کالا در ترب همراه با تصویر، قیمت، اطلاعات فروشنده و لینک مستقیم.",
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


def _price(item, language):
    value = _field(item, "price", "price_toman")
    if value in (None, "", 0, "0"):
        text = _field(item, "price_text", "price_prefix")
        if text:
            return str(text)
        return "قیمت نامشخص" if language == "fa" else "Price unavailable"
    try:
        amount = int(float(str(value).replace(",", "")))
        rendered = f"{amount:,}"
        return f"{rendered} تومان" if language == "fa" else f"{rendered} Toman"
    except (TypeError, ValueError):
        return str(value)


def _product_name(item, language):
    names = ("name1", "name2", "name", "title") if language == "fa" else ("name2", "name1", "name", "title")
    return str(_field(item, *names) or ("کالای بدون نام" if language == "fa" else "Unnamed product"))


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


def _caption(item, index, language, details=None):
    title = escape(_product_name(item, language))
    lines = [f"<b>{index}. {title}</b>", ""]
    fa_name = _field(item, "name1")
    en_name = _field(item, "name2")
    if fa_name and en_name and str(fa_name).strip() != str(en_name).strip():
        secondary = en_name if language == "fa" else fa_name
        label = "🌐 نام انگلیسی: " if language == "fa" else "🇮🇷 Persian name: "
        lines.append(label + escape(str(secondary)))
    lines.append(("💰 قیمت: " if language == "fa" else "💰 Price: ") + escape(_price(item, language)))
    shop = _field(item, "shop_text", "shop_name", "shop")
    if shop:
        lines.append(("🏪 فروشنده: " if language == "fa" else "🏪 Seller: ") + escape(str(shop)))
    stock = _field(item, "stock_status")
    if stock:
        lines.append(("📦 وضعیت: " if language == "fa" else "📦 Availability: ") + escape(str(stock)))
    city = _field(item, "delivery_city_name")
    if city:
        lines.append(("🚚 شهر ارسال: " if language == "fa" else "🚚 Ships from: ") + escape(str(city)))
    details = details if isinstance(details, dict) else {}
    availability = details.get("availability")
    if availability is not None:
        label = ("🟢 موجود" if language == "fa" else "🟢 In stock") if availability else ("🔴 ناموجود" if language == "fa" else "🔴 Out of stock")
        lines.append(label)
    if item.get("is_authentic") or details.get("is_authentic"):
        lines.append("🛡 اصالت کالا تأیید شده" if language == "fa" else "🛡 Authenticity verified")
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
        lines.append("📋 " + ("مشخصات کلیدی:" if language == "fa" else "Key specifications:"))
        for key, val in spec_items[:4]:
            pair = f"{key}: {val}" if key else str(val)
            lines.append("• " + escape(pair))
    breadcrumbs = details.get("breadcrumbs")
    if isinstance(breadcrumbs, list):
        crumb_names = [str(x.get("title") or x.get("name")) for x in breadcrumbs if isinstance(x, dict) and (x.get("title") or x.get("name"))]
        if crumb_names:
            lines.append(("🗂 دسته‌بندی: " if language == "fa" else "🗂 Category: ") + escape(" › ".join(crumb_names[-3:])))
    badges = item.get("badges")
    if isinstance(badges, list):
        labels = [str(x.get("text") or x.get("title")) for x in badges if isinstance(x, dict) and (x.get("text") or x.get("title"))]
        if labels:
            lines.append(("🏷 ویژگی‌ها: " if language == "fa" else "🏷 Highlights: ") + escape("، ".join(labels[:3])))
    return "\n".join(lines)[:1000]


def _results(payload):
    products = payload.get("results") or []
    # Sponsored cards are not mixed into ordinary organic search results.
    return [item for item in products if isinstance(item, dict) and not item.get("is_adv")]


@client.Command(command=r"STorob (.+)")
async def torobsearch(event):
    language = _language(event)
    query = (event.pattern_match.group(1) or "").strip()[:100]
    if not query:
        return await event.edit("نام کالا را بعد از دستور وارد کن." if language == "fa" else "Enter a product name after the command.")

    await event.edit("⏳ در حال جستجو در ترب..." if language == "fa" else "⏳ Searching Torob...")
    try:
        payload = await asyncio.to_thread(search_torob, query)
        products = _results(payload)[:8]
        if not products:
            return await event.edit(
                f"🔎 برای «{escape(query)}» کالایی پیدا نشد." if language == "fa"
                else f"🔎 No products found for “{escape(query)}”."
            )

        count = payload.get("count", len(products))
        corrected = (payload.get("spellcheck") or {}).get("corrected_query")
        title = "🛍 نتایج ترب" if language == "fa" else "🛍 Torob search results"
        summary = f"<b>{title}</b>\n🔎 {escape(query)}"
        if corrected and str(corrected).casefold() != query.casefold():
            summary += ("\n💡 عبارت پیشنهادی: " if language == "fa" else "\n💡 Did you mean: ") + escape(str(corrected))
        summary += (f"\n📦 تعداد کل: {count}" if language == "fa" else f"\n📦 Total matches: {count}")
        await event.edit(summary, parse_mode="html")

        image_urls = [_image_url(item) for item in products]
        images, details_list = await asyncio.gather(
            asyncio.gather(*(asyncio.to_thread(_download_image, url) for url in image_urls)),
            asyncio.gather(*(asyncio.to_thread(_product_details, item) for item in products)),
        )

        for index, (item, image_data, details) in enumerate(zip(products, images, details_list), 1):
            caption = _caption(item, index, language, details)
            url = _product_url(item)
            buttons = [[Button.url("🔗 مشاهده در ترب" if language == "fa" else "🔗 View on Torob", url)]] if url else None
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
        await event.edit("⏱️ پاسخ ترب بیش از حد طول کشید؛ کمی بعد دوباره امتحان کن." if language == "fa" else "⏱️ Torob timed out. Please try again shortly.")
    except requests.RequestException as exc:
        client.LOGS.warning("Torob request failed: %s", exc)
        await event.edit("❌ ارتباط با ترب برقرار نشد؛ بعداً دوباره تلاش کن." if language == "fa" else "❌ Could not connect to Torob. Please try again later.")
    except (ValueError, TypeError, KeyError) as exc:
        client.LOGS.warning("Torob response could not be parsed: %s", exc)
        await event.edit("❌ پاسخ ترب قابل پردازش نبود." if language == "fa" else "❌ Torob returned an invalid response.")
