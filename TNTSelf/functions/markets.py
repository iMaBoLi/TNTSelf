"""Fetching of TGJU market rows and crypto prices, shared by the market plugins."""
import re
import time
from concurrent.futures import ThreadPoolExecutor

from bs4 import BeautifulSoup

from TNTSelf import client
from TNTSelf.functions import httpclient

SOURCES = {
    "gold": "https://www.tgju.org/gold-chart",
    "coin": "https://www.tgju.org/coin",
    "currency": "https://www.tgju.org/currency",
    "home": "https://www.tgju.org/",
}
CACHE_TTL = 60
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36",
           "Accept-Language": "fa,en;q=0.8"}
NOBITEX = "https://api.nobitex.ir/market/stats"
COINGECKO = "https://api.coingecko.com/api/v3/coins/markets"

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
