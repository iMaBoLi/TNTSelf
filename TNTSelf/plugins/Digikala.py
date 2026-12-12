from TNTSelf import client
from urllib.parse import quote
import aiohttp
import asyncio
import os
import re
import secrets


__NAME__ = "Digikala"
__INFO__ = {
    "Help": "Search Digikala products with prices, discounts, ratings and product links.",
    "Help_fa": "جستجوی محصولات دیجی‌کالا همراه قیمت، تخفیف، امتیاز، فروشنده و لینک محصول.",
    "Commands": {
        "{CMD}SDigi <Query>": {
            "Help": "Search products on Digikala.",
            "Help_fa": "جستجوی محصول در دیجی‌کالا.",
            "Input": {"<Query>": "Product name or keywords"},
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "searching": "🛍 **Searching Digikala...**",
    "empty": "🔎 **No products found for:** `{}`",
    "failed": "⚠️ **Digikala is temporarily unavailable. Try again later.**",
    "results": "🛍 **Digikala results for:** `{}` · {} products",
}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
    "Accept": "application/json",
    "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.7",
}


def _price(product):
    variant = product.get("default_variant") or {}
    price = variant.get("price") or {}
    selling = price.get("selling_price") or price.get("rrp_price") or 0
    original = price.get("rrp_price") or selling
    try:
        selling, original = int(selling), int(original)
    except (TypeError, ValueError):
        selling, original = 0, 0
    discount = price.get("discount_percent")
    if discount is None and original > selling > 0:
        discount = round((original - selling) * 100 / original)
    return selling, original, int(discount or 0)


def _image(product):
    images = product.get("images") or {}
    main = images.get("main") or {}
    url = main.get("url") or product.get("image_url") or ""
    if isinstance(url, list):
        url = next((x for x in url if isinstance(x, str) and x.startswith("http")), "")
    return url if isinstance(url, str) and url.startswith("http") else ""


def _url(product):
    uri = (product.get("url") or {}).get("uri") or ""
    if uri.startswith("http"):
        return uri
    return "https://www.digikala.com" + (uri if uri.startswith("/") else "/" + uri if uri else "")


def _caption(product):
    title = re.sub(r"\s+", " ", str(product.get("title_fa") or product.get("title_en") or "محصول بدون نام")).strip()
    english = str(product.get("title_en") or "").strip()
    selling, original, discount = _price(product)
    rating = product.get("rating") or {}
    rate = rating.get("rate") or rating.get("average") or "-"
    count = rating.get("count") or rating.get("review_count") or 0
    variant = product.get("default_variant") or {}
    seller = variant.get("seller") or {}
    seller_name = seller.get("title") or seller.get("name") or "نامشخص"
    status = variant.get("status") or {}
    status_title = status.get("title") if isinstance(status, dict) else status
    product_id = product.get("id") or "-"
    lines = [
        f"🛍 **{title[:180]}**",
        f"🆔 **کد کالا:** `{product_id}`",
        f"💰 **قیمت:** {selling:,} تومان" if selling else "💰 **قیمت:** ناموجود/اعلام‌نشده",
    ]
    if original > selling > 0:
        lines.append(f"🏷 **قیمت قبل:** {original:,} تومان · 🔻 **تخفیف:** {discount}%")
    lines.extend([
        f"⭐ **امتیاز:** {rate} · **تعداد نظر:** {count}",
        f"🏪 **فروشنده:** {seller_name}",
    ])
    if status_title:
        lines.append(f"📦 **وضعیت:** {status_title}")
    if english and english.casefold() != title.casefold():
        lines.append(f"**نام انگلیسی:** {english[:120]}")
    lines.append(f"🔗 [مشاهده محصول]({_url(product)})")
    return "\n".join(lines)[:1024]


async def _search(query):
    timeout = aiohttp.ClientTimeout(total=22, connect=8)
    url = "https://api.digikala.com/v1/search/?q=" + quote(query, safe="")
    async with aiohttp.ClientSession(timeout=timeout, headers=HEADERS) as session:
        async with session.get(url) as response:
            if response.status != 200:
                raise RuntimeError(f"Digikala HTTP {response.status}")
            data = await response.json(content_type=None)
    products = data.get("data", {}).get("products", [])
    return [p for p in products if isinstance(p, dict)][:10]


async def _save_image(url, path):
    timeout = aiohttp.ClientTimeout(total=18, connect=8)
    async with aiohttp.ClientSession(timeout=timeout, headers=HEADERS) as session:
        async with session.get(url) as response:
            if response.status != 200 or not response.headers.get("Content-Type", "").startswith("image/"):
                raise RuntimeError("Invalid product image")
            total = 0
            with open(path, "wb") as output:
                async for chunk in response.content.iter_chunked(64 * 1024):
                    total += len(chunk)
                    if total > 8 * 1024 * 1024:
                        raise RuntimeError("Image too large")
                    output.write(chunk)


@client.Command(command=r"SDigi (.+)", limitCmd=10)
async def digikalasearch(event):
    query = event.pattern_match.group(1).strip()[:120]
    await event.edit(client.getstrings(STRINGS)["searching"])
    files = []
    try:
        products = await _search(query)
        if not products:
            return await event.edit(client.getstrings(STRINGS)["empty"].format(query))
        captions = []
        media = []
        for product in products:
            caption = _caption(product)
            image = _image(product)
            if image:
                path = os.path.join(event.client.PATH, f"DIGI-{secrets.token_hex(6)}.jpg")
                try:
                    await _save_image(image, path)
                    files.append(path)
                    media.append(path)
                    captions.append(caption)
                    continue
                except Exception:
                    if os.path.exists(path):
                        os.remove(path)
            captions.append(caption)
        # Send all product cards as one Telegram album where images exist.
        if media:
            album_captions = captions[:len(media)]
            await event.client.send_file(event.chat_id, media, caption=album_captions, force_document=False)
            # Products without images remain in the same result message when practical.
            text_only = [captions[i] for i, product in enumerate(products) if not _image(product)]
            if text_only:
                await event.client.send_message(event.chat_id, "\n\n━━━━━━━━━━━━━━\n\n".join(text_only)[:3500], link_preview=False)
        else:
            await event.client.send_message(event.chat_id, "\n\n━━━━━━━━━━━━━━\n\n".join(captions)[:3900], link_preview=False)
        await event.delete()
    except Exception as exc:
        client.LOGS.warning("Digikala search failed: %s", type(exc).__name__)
        await event.edit(client.getstrings(STRINGS)["failed"])
    finally:
        for path in files:
            try:
                if os.path.exists(path):
                    os.remove(path)
            except OSError:
                pass
