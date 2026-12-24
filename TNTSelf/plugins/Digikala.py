from __future__ import annotations

import re
from html import escape
from urllib.parse import quote

import aiohttp
from pyrogram.types import LinkPreviewOptions

from TNTSelf import client
from TNTSelf.compat import Button

__NAME__ = "Digikala"
__INFO__ = {
    "Help": "Search Digikala With Prices, Discounts, Ratings, Sellers, Photos And Full Specifications, All In One Message.",
    "Commands": {
        "{CMD}SDigi <Query> [options]": {
            "Help": "Search Products On Digikala. Results Come In A Single Message.",
            "Input": {
                "<Query>": "Product Name Or Keywords",
                "[options]": "-cheap (Lowest Price), -exp (Highest Price), -best (Best Rated), "
                             "-off (Biggest Discount), -avail (In Stock Only), "
                             "-max=<Toman> / -min=<Toman> (Price Range), -n=<1-10> (Count)",
            },
        },
        "{CMD}DigiInfo <ID or link>": {
            "Help": "Full Product Page: Photos, Rating, Colors, Sellers, Warranty, Specifications And Review.",
            "Input": {"<ID or link>": "Digikala Product ID (Dkp-123) Or Product URL"},
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "searching": "🛍 <b>Searching Digikala...</b>",
    "loading": "📄 <b>Loading Product...</b>",
    "empty": "🔎 <b>No Products Found For:</b> <code>{}</code>",
    "failed": "⚠️ <b>Digikala Is Temporarily Unavailable. Try Again Later.</b>",
    "notfound": "❌ <b>Product Not Found.</b>",
}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
    "Accept": "application/json",
    "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.7",
}
SEARCH_URL = "https://api.digikala.com/v1/search/"
PRODUCT_URL = "https://api.digikala.com/v2/product/{}/"
MAX_LEN = 4096


# ---------------------------------------------------------------- helpers

def _int(value, default=0):
    try:
        return int(float(str(value).replace(",", "")))
    except (TypeError, ValueError):
        return default


def _clean(value, limit=None):
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(value or ""))).strip()
    return text[:limit] if limit else text


def _first_url(value):
    if isinstance(value, str):
        return value if value.startswith("http") else ""
    if isinstance(value, list):
        for entry in value:
            found = _first_url(entry)
            if found:
                return found
    if isinstance(value, dict):
        return _first_url(value.get("url") or value.get("src"))
    return ""


def _price(product):
    variant = product.get("default_variant") or {}
    price = variant.get("price") or {}
    selling = _int(price.get("selling_price") or price.get("rrp_price"))
    original = _int(price.get("rrp_price")) or selling
    discount = price.get("discount_percent")
    if not discount and original > selling > 0:
        discount = round((original - selling) * 100 / original)
    return selling, original, _int(discount)


def _money(rial):
    """Digikala prices are in Rial; show Toman."""
    return f"{rial // 10:,} Toman"


def _rating(product):
    rating = product.get("rating") or {}
    rate = rating.get("rate")
    count = _int(rating.get("count") or rating.get("review_count"))
    try:
        rate = float(rate)
        if rate > 5:  # search results use a 0-100 scale
            rate /= 20
    except (TypeError, ValueError):
        rate = None
    return rate, count


def _stars(rate):
    if rate is None:
        return "-"
    full = int(round(rate))
    return "★" * full + "☆" * (5 - full) + f" {rate:.1f}"


def _image(product):
    images = product.get("images") or {}
    return _first_url(images.get("main")) or _first_url(product.get("image_url"))


def _url(product):
    uri = (product.get("url") or {}).get("uri") or ""
    if uri.startswith("http"):
        return uri
    if uri:
        return "https://www.digikala.com" + (uri if uri.startswith("/") else "/" + uri)
    return f"https://www.digikala.com/product/dkp-{product.get('id')}/"


def _available(product):
    status = str(product.get("status") or "").lower()
    if status:
        return status == "marketable"
    return bool((product.get("default_variant") or {}).get("price"))


def _link(label, url):
    return f'<a href="{escape(url, quote=True)}">{label}</a>'


def _parse_options(text):
    opts = {"sort": None, "avail": False, "min": None, "max": None, "n": 6}
    words = []
    for word in text.split():
        low = word.lower()
        if low in ("-cheap", "-exp", "-best", "-off"):
            opts["sort"] = low[1:]
        elif low == "-avail":
            opts["avail"] = True
        elif re.fullmatch(r"-(min|max|n)=\d+", low):
            key, val = low[1:].split("=")
            opts[key] = int(val)
        else:
            words.append(word)
    opts["n"] = max(1, min(opts["n"], 10))
    return " ".join(words).strip()[:120], opts


async def _get_json(url, params=None):
    timeout = aiohttp.ClientTimeout(total=22, connect=8)
    async with aiohttp.ClientSession(timeout=timeout, headers=HEADERS) as session:
        async with session.get(url, params=params) as response:
            if response.status == 404:
                return None
            if response.status != 200:
                raise RuntimeError(f"Digikala HTTP {response.status}")
            return await response.json(content_type=None)


async def _search(query, opts):
    params = {"q": query}
    if opts["avail"]:
        params["has_selling_stock"] = 1
    if opts["min"]:
        params["price[min]"] = opts["min"] * 10
    if opts["max"]:
        params["price[max]"] = opts["max"] * 10
    data = await _get_json(SEARCH_URL, params)
    products = [p for p in ((data or {}).get("data") or {}).get("products", []) if isinstance(p, dict)]
    if opts["avail"]:
        products = [p for p in products if _available(p)]
    sort = opts["sort"]
    if sort == "cheap":
        products = sorted(products, key=lambda p: (_price(p)[0] or 10**15))
    elif sort == "exp":
        products = sorted(products, key=lambda p: -_price(p)[0])
    elif sort == "best":
        products = sorted(products, key=lambda p: (-(_rating(p)[0] or 0), -_rating(p)[1]))
    elif sort == "off":
        products = sorted(products, key=lambda p: -_price(p)[2])
    return products[:opts["n"]], (((data or {}).get("data") or {}).get("pager") or {}).get("total_items")


# ---------------------------------------------------------------- search card

def _card(product, index, detail=True):
    title = _clean(product.get("title_fa") or product.get("title_en") or "Unnamed product", 150)
    english = _clean(product.get("title_en"), 100)
    selling, original, discount = _price(product)
    rate, count = _rating(product)
    variant = product.get("default_variant") or {}
    seller = (variant.get("seller") or {})
    lines = [f"<b>{index}. {escape(title)}</b>"]
    if english and english.casefold() != title.casefold():
        lines.append(f"🔤 {escape(english)}")
    if not _available(product) or not selling:
        lines.append("🔴 Out Of Stock")
    else:
        price_line = f"💰 <b>{_money(selling)}</b>"
        if original > selling:
            price_line += f"  <s>{_money(original)}</s>  🔻 {discount}%"
        lines.append(price_line)
    lines.append(f"⭐ {_stars(rate)}" + (f" ({count:,} reviews)" if count else ""))
    if seller.get("title") or seller.get("name"):
        lines.append("🏪 " + escape(str(seller.get("title") or seller.get("name"))))
    if detail:
        warranty = (variant.get("warranty") or {}).get("title_fa")
        if warranty:
            lines.append("🛡 " + escape(_clean(warranty, 80)))
        color = (variant.get("color") or {}).get("title")
        if color:
            lines.append("🎨 " + escape(str(color)))
        badges = [b.get("text") or b.get("title") for b in product.get("product_badges") or [] if isinstance(b, dict)]
        badges = [str(b) for b in badges if b]
        if badges:
            lines.append("🏷 " + escape(", ".join(badges[:3])))
        category = (product.get("data_layer") or {}).get("category")
        if category:
            lines.append("🗂 " + escape(str(category)))
    links = [f"🆔 <code>dkp-{product.get('id')}</code>"]
    image = _image(product)
    if image:
        links.append(_link("🖼 Photo", image))
    links.append(_link("🔗 Digikala", _url(product)))
    lines.append(" · ".join(links))
    return "\n".join(lines)


def _fit(header, products):
    for detail in (True, False):
        text = header + "\n\n" + "\n\n".join(_card(p, i, detail) for i, p in enumerate(products, 1))
        if len(text) <= MAX_LEN:
            return text
    items = list(products)
    while len(items) > 1:
        items.pop()
        text = header + "\n\n" + "\n\n".join(_card(p, i, False) for i, p in enumerate(items, 1))
        if len(text) <= MAX_LEN:
            return text
    return (header + "\n\n" + _card(items[0], 1, False))[:MAX_LEN]


def _preview(url):
    if not url:
        return {}
    return {"link_preview_options": LinkPreviewOptions(url=url, show_above_text=True, prefer_large_media=True)}


@client.Command(command=r"SDigi (.+)", limitCmd=10)
async def digikalasearch(event):
    strings = client.getstrings(STRINGS)
    query, opts = _parse_options(event.pattern_match.group(1))
    if not query:
        return await event.edit(strings["empty"].format(""), parse_mode="html")
    await event.edit(strings["searching"], parse_mode="html")
    try:
        products, total = await _search(query, opts)
        if not products:
            return await event.edit(strings["empty"].format(escape(query)), parse_mode="html")
        header = f"🛍 <b>Digikala Results For:</b> <code>{escape(query)}</code>"
        tags = {"cheap": "cheapest first", "exp": "most expensive first", "best": "best rated", "off": "biggest discount"}
        extras = []
        if opts["sort"]:
            extras.append(tags[opts["sort"]])
        if opts["avail"]:
            extras.append("in stock")
        if opts["min"] or opts["max"]:
            extras.append(f"{opts['min'] or 0:,} - {opts['max'] or '∞'} Toman" if opts["max"] else f"from {opts['min']:,} Toman")
        if extras:
            header += "\n🔧 " + " · ".join(extras)
        header += f"\n📦 Showing {len(products)}" + (f" of {total:,}" if total else "")
        text = _fit(header, products)
        first_image = next((_image(p) for p in products if _image(p)), "")
        buttons = [[Button.url(f"{i}. {_clean(p.get('title_fa') or p.get('title_en'), 40)}", _url(p))]
                   for i, p in enumerate(products, 1)]
        await event.edit(text, parse_mode="html", buttons=buttons, **_preview(first_image))
    except Exception as exc:
        client.LOGS.warning("Digikala search failed: %s", type(exc).__name__)
        await event.edit(strings["failed"], parse_mode="html")


# ---------------------------------------------------------------- product page

def _specs_lines(product, limit_groups=4, limit_rows=6):
    lines = []
    groups = product.get("specifications") or []
    for group in groups[:limit_groups]:
        if not isinstance(group, dict):
            continue
        rows = []
        for attr in (group.get("attributes") or [])[:limit_rows]:
            title = _clean(attr.get("title"), 50)
            values = ", ".join(_clean(v, 60) for v in (attr.get("values") or []) if v)
            if title and values:
                rows.append(f"• {escape(title)}: {escape(values)}")
        if rows:
            name = _clean(group.get("title"), 50)
            lines.append(f"<b>{escape(name)}</b>" if name else "")
            lines.extend(rows)
    return lines


def _detail_text(product, trim=0):
    title = _clean(product.get("title_fa") or product.get("title_en"), 200)
    english = _clean(product.get("title_en"), 120)
    selling, original, discount = _price(product)
    rate, count = _rating(product)
    lines = [f"🛍 <b>{escape(title)}</b>"]
    if english and english.casefold() != title.casefold():
        lines.append(f"🔤 {escape(english)}")
    lines.append(f"🆔 <code>Dkp-{product.get('id')}</code>")
    category = (product.get("category") or {}).get("title_fa")
    brand = (product.get("brand") or {}).get("title_fa")
    if brand:
        lines.append("🏭 " + escape(str(brand)))
    if category:
        lines.append("🗂 " + escape(str(category)))
    lines.append("")
    if not selling or not _available(product):
        lines.append("🔴 Out Of Stock")
    else:
        line = f"💰 <b>{_money(selling)}</b>"
        if original > selling:
            line += f"  <s>{_money(original)}</s>  🔻 {discount}%"
        lines.append(line)
    lines.append(f"⭐ {_stars(rate)}" + (f" ({count:,} reviews)" if count else ""))

    variants = [v for v in product.get("variants") or [] if isinstance(v, dict)]
    colors = []
    for v in variants:
        name = (v.get("color") or {}).get("title")
        if name and name not in colors:
            colors.append(str(name))
    if not colors:
        colors = [str(c.get("title")) for c in product.get("colors") or [] if isinstance(c, dict) and c.get("title")]
    if colors:
        lines.append("🎨 " + escape(", ".join(colors[:10])))

    offers = []
    for v in variants:
        p = _int(((v.get("price") or {}).get("selling_price")))
        if p:
            offers.append((p, v))
    offers.sort(key=lambda x: x[0])
    if offers:
        lines.append("")
        lines.append("🏪 <b>Sellers</b>")
        seen = set()
        for p, v in offers:
            seller = _clean((v.get("seller") or {}).get("title") or "Unknown", 40)
            warranty = _clean((v.get("warranty") or {}).get("title_fa"), 40)
            key = (seller, p)
            if key in seen:
                continue
            seen.add(key)
            row = f"• {escape(seller)} - {_money(p)}"
            if warranty:
                row += f" - {escape(warranty)}"
            lines.append(row)
            if len(seen) >= (4 if not trim else 2):
                break
    spec_lines = _specs_lines(product, 4 - min(trim, 3), 6 - min(trim, 4))
    if spec_lines:
        lines.append("")
        lines.append("📋 <b>Specifications</b>")
        lines.extend(spec_lines)
    review = _clean((product.get("review") or {}).get("description"), 500 if not trim else 150)
    if review:
        lines.append("")
        lines.append("📝 " + escape(review))
    images = []
    for entry in ((product.get("images") or {}).get("list") or [])[:6]:
        u = _first_url(entry)
        if u:
            images.append(u)
    if images:
        lines.append("")
        lines.append("🖼 " + " · ".join(_link(str(i), u) for i, u in enumerate(images, 1)))
    lines.append(_link("🔗 Open on Digikala", _url(product)))
    return "\n".join(lines)


@client.Command(command=r"DigiInfo (.+)", limitCmd=10)
async def digikalainfo(event):
    strings = client.getstrings(STRINGS)
    raw = event.pattern_match.group(1).strip()
    match = re.search(r"dkp-(\d+)", raw, re.I) or re.fullmatch(r"(\d+)", raw)
    if not match:
        return await event.edit(strings["notfound"], parse_mode="html")
    product_id = match.group(1)
    await event.edit(strings["loading"], parse_mode="html")
    try:
        data = await _get_json(PRODUCT_URL.format(product_id))
        product = ((data or {}).get("data") or {}).get("product")
        if not isinstance(product, dict):
            return await event.edit(strings["notfound"], parse_mode="html")
        text = ""
        for trim in range(5):
            text = _detail_text(product, trim)
            if len(text) <= MAX_LEN:
                break
        text = text[:MAX_LEN]
        await event.edit(
            text, parse_mode="html",
            buttons=[[Button.url("🔗 Digikala", _url(product))]],
            **_preview(_image(product)),
        )
    except Exception as exc:
        client.LOGS.warning("Digikala info failed: %s", type(exc).__name__)
        await event.edit(strings["failed"], parse_mode="html")
