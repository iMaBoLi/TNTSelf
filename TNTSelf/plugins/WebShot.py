import asyncio
import base64
import ipaddress
import os
import secrets
import shlex
import shutil
import socket
import tempfile
import time
from urllib.parse import urlsplit

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

from TNTSelf import client

__NAME__ = "Web Shot"
__INFO__ = {
    "Help": "Capture Screenshots Of Public Websites: Viewport, Full Page, A Single Element Or PDF, With Mobile/Tablet/Dark Modes, Size, Delay And More.",
    "Commands": {
        "{CMD}WebShot <URL> [Options]": {
            "Help": "Capture The Visible Viewport Of A Website.",
            "Input": {"<URL>": "Website Address, With Or Without Https://",
                      "[Options]": "Mobile Tablet Dark Clean Photo Jpg Webp Pdf Full W=1280 h=720 Scale=2 Delay=3 Sel=<css> Hide=<css> Wait=<css>"},
        },
        "{CMD}WebShotFull <URL> [Options]": {"Help": "Capture The Complete Page, Including Content Below The Fold."},
        "{CMD}WebShotMobile <URL> [Options]": {"Help": "Capture As A Phone (390x844, Touch UA). Add `full` For The Whole Page."},
        "{CMD}WebShotElement <URL> <CSS Selector>": {"Help": "Capture Only One Element, e.g. WebShotElement example.com #main"},
        "{CMD}WebShotPDF <URL> [Options]": {"Help": "Save The Page As A PDF."},
        "{CMD}WebShotSet <Key> <Value>": {
            "Help": "Set Defaults. Keys: Width, Height, Scale (1-3), Delay (0-15 Sec), Format (Png|Jpg|Webp), Mode (Document|Photo), Dark (On|Off), Clean (On|Off).",
        },
        "{CMD}WebShotDebug": {"Help": "Self-test: Checks That Chromium + Chromedriver Start And Shows The Real Error If Not."},
        "{CMD}WebShotInfo": {"Help": "Show Defaults And Available Options."},
        "{CMD}WebShotReset": {"Help": "Reset The Defaults."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "screensite": "**{STR} Screenshot Captured Successfully!**\n\n**{STR} Site:** ( `{}` )\n**{STR} Title:** ( `{}` )\n**{STR} Type:** ( `{}` )  **Time:** ( `{}s` )",
    "invsite": "**{STR} Could Not Capture This Website:**\n\n`{}`",
    "wait": "**֍ Opening The Website And Capturing The Page...**",
    "too_large": "⚠️ This Page Is Too Large To Capture Safely.",
    "usage": "**֍ Send A Website URL**, e.g. `WebShot example.com mobile dark`.",
    "set": "**{STR} Screenshot Default** `{}` **=** `{}`",
    "badset": "**{STR} Invalid Key/Value.** Send `WebShotInfo` To See The Options.",
    "reset": "**{STR} Screenshot Defaults Were Reset.**",
}
_CAPTURE_LOCK = asyncio.Semaphore(1)
MAX_FULL_WIDTH = 8192
MAX_FULL_HEIGHT = 60000
MAX_PIXELS = 60000000
TILE_PIXELS = 3000000  # device pixels per capture; keeps Chromium memory low on small containers
TILE_HEIGHT = 4000  # css px per capture; Chrome renders blank past ~16k texture pixels
MOBILE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
             "Version/17.4 Mobile/15E148 Safari/604.1")
CLEAN_CSS = ("[id*=cookie i],[class*=cookie i],[id*=consent i],[class*=consent i],[id*=gdpr i],[class*=gdpr i],"
             "[class*=newsletter i],[id*=popup i],[class*=popup i],[class*=overlay i]{display:none!important}"
             "html,body{overflow:auto!important}")
DEFAULTS = {"width": 1920, "height": 1080, "scale": 2, "delay": 0, "format": "png", "mode": "document", "dark": "off", "clean": "off"}
LIMITS = {"width": (320, 3840), "height": (320, 4000), "scale": (1, 3), "delay": (0, 15)}


# ---- helpers -------------------------------------------------------------------------
def _validate_public_url(url):
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Only Public HTTP/HTTPS Websites Are Supported.")
    if parsed.username or parsed.password:
        raise ValueError("URLs Containing Credentials Are Not Supported.")
    host = parsed.hostname
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    records = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    addresses = {record[4][0].split("%", 1)[0] for record in records}
    if not addresses:
        raise ValueError("The Website Host Could Not Be Resolved.")
    for address in addresses:
        if not ipaddress.ip_address(address).is_global:
            raise ValueError("Private And Local Network Addresses Are Blocked.")
    return url


def parse_args(text, defaults, force=None):
    """Split `<url> opt opt k=v` into (url, options dict)."""
    try:
        tokens = shlex.split(text)
    except ValueError:
        tokens = text.split()
    if not tokens:
        return None, None
    url = tokens.pop(0)
    if not url.lower().startswith(("http://", "https://")):
        url = "https://" + url
    else:  # "Https://Site" -> lowercase scheme only
        url = url.split("://", 1)[0].lower() + "://" + url.split("://", 1)[1]
    opts = {"width": defaults["width"], "height": defaults["height"], "scale": defaults["scale"], "delay": defaults["delay"],
            "mobile": False, "tablet": False, "hide": None, "wait": None, "dark": defaults["dark"] == "on", "clean": defaults["clean"] == "on", "full": False,
            "format": "pdf" if defaults["format"] == "pdf" else defaults["format"], "photo": defaults["mode"] == "photo", "selector": None}
    for token in tokens:
        low = token.lower()
        if low in ("mobile", "phone"):
            opts["mobile"] = True
        elif low == "tablet":
            opts["tablet"] = True
        elif low in ("dark", "night"):
            opts["dark"] = True
        elif low in ("clean", "noads", "nobanner"):
            opts["clean"] = True
        elif low in ("full", "fullpage"):
            opts["full"] = True
        elif low in ("photo", "image"):
            opts["photo"] = True
        elif low in ("jpg", "jpeg"):
            opts["format"] = "jpg"
        elif low == "webp":
            opts["format"] = "webp"
        elif low == "png":
            opts["format"] = "png"
        elif low == "pdf":
            opts["format"] = "pdf"
        elif "=" in token:
            key, value = token.split("=", 1)
            key = {"w": "width", "h": "height", "s": "scale", "d": "delay"}.get(key.lower(), key.lower())
            if key in ("sel", "selector"):
                opts["selector"] = value
            elif key == "hide":
                opts["hide"] = value
            elif key == "wait":
                opts["wait"] = value
            elif key in LIMITS and value.replace(".", "", 1).isdigit():
                low_, high_ = LIMITS[key]
                number = float(value)
                opts[key] = max(low_, min(high_, int(number) if key != "scale" else number))
    if force:
        opts.update(force)
    if opts["tablet"] and not opts["mobile"]:
        opts["width"], opts["height"] = 820, 1180
        opts["scale"] = max(opts["scale"], 2)
    if opts["mobile"]:
        opts["width"], opts["height"] = (opts["width"] if opts["width"] < 800 else 390), (opts["height"] if opts["height"] < 1000 and opts["width"] < 800 else 844)
        if opts["scale"] < 2:
            opts["scale"] = 2
    return url, opts


def _defaults(db):
    saved = db.get_key("SS_DEFAULTS")
    merged = dict(DEFAULTS)
    if isinstance(saved, dict):
        merged.update({k: v for k, v in saved.items() if k in DEFAULTS})
    return merged


def _clean_error(exc):
    """Selenium errors end in a long native stack trace; keep only the human readable part."""
    text = getattr(exc, "msg", None) or str(exc)
    text = text.split("Stacktrace:")[0].split("\n#0 ")[0].strip()
    return (text or type(exc).__name__)[:400]


def _create_driver(opts):
    binary = os.getenv("CHROME_BIN") or shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
    profile = tempfile.mkdtemp(prefix="ss-profile-")
    options = Options()
    if binary:
        options.binary_location = binary
    for argument in (
        "--headless=new", "--no-sandbox", "--disable-setuid-sandbox", "--no-zygote", "--disable-dev-shm-usage", "--disable-gpu",
        "--disable-software-rasterizer", "--hide-scrollbars", "--disable-extensions", "--disable-background-networking",
        "--disable-sync", "--disable-default-apps", "--no-first-run", "--no-default-browser-check", "--mute-audio",
        "--force-color-profile=srgb", "--font-render-hinting=none", "--lang=en-US",
        "--disable-blink-features=AutomationControlled", f"--user-data-dir={profile}",
        f"--window-size={opts['width']},{opts['height']}",
    ):
        options.add_argument(argument)
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.page_load_strategy = "eager"
    driver_path = os.getenv("CHROMEDRIVER") or shutil.which("chromedriver")
    attempts = []
    if driver_path and os.path.exists(driver_path):
        attempts.append(Service(executable_path=driver_path))
    attempts.append(Service())  # Selenium Manager: finds / downloads a matching driver
    last = None
    for service in attempts:
        try:
            driver = webdriver.Chrome(service=service, options=options)
            driver.set_page_load_timeout(45)
            driver.set_script_timeout(20)
            driver._ss_profile = profile
            return driver
        except Exception as exc:
            last = exc
    shutil.rmtree(profile, ignore_errors=True)
    raise RuntimeError("Could Not Start The Browser: " + _clean_error(last))


STEALTH_JS = """
Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
window.chrome = window.chrome || {runtime: {}};
"""
BLOCK_TITLES = ("just a moment", "attention required", "access denied", "checking your browser", "verify you are human", "ddos protection")


def _stealth(driver, mobile):
    """Hide the headless fingerprint so bot-protection (Cloudflare etc.) is less likely to block us."""
    try:
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": STEALTH_JS})
        if not mobile:
            ua = driver.execute_script("Return navigator.userAgent").replace("HeadlessChrome", "Chrome")
            driver.execute_cdp_cmd("Network.setUserAgentOverride", {"userAgent": ua, "acceptLanguage": "en-US,en;q=0.9"})
    except Exception:
        pass


def _blocked(driver):
    try:
        return any(t in (driver.title or "").lower() for t in BLOCK_TITLES)
    except Exception:
        return False


def _emulate(driver, opts):
    _stealth(driver, opts["mobile"])
    driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
        "width": opts["width"], "height": opts["height"], "deviceScaleFactor": float(opts["scale"]),
        "mobile": bool(opts["mobile"] or opts.get("tablet")),
    })
    if opts["mobile"]:
        driver.execute_cdp_cmd("Emulation.setUserAgentOverride", {"userAgent": MOBILE_UA})
        try:
            driver.execute_cdp_cmd("Emulation.setTouchEmulationEnabled", {"enabled": True})
        except Exception:
            pass
    if opts.get("tablet") and not opts["mobile"]:
        driver.execute_cdp_cmd("Emulation.setUserAgentOverride", {"userAgent": MOBILE_UA.replace("iPhone; CPU iPhone", "iPad; CPU").replace("Mobile/", "")})
    if opts["dark"]:
        driver.execute_cdp_cmd("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-color-scheme", "value": "dark"}]})


def _wait_for_page(driver, opts, scroll):
    deadline = time.time() + 20
    while time.time() < deadline:
        try:
            if driver.execute_script("return document.readyState") in ("interactive", "complete"):
                break
        except Exception:
            break
        time.sleep(0.25)
    if opts["clean"]:
        try:
            driver.execute_script("var s=document.createElement('style');s.textContent=arguments[0];document.head.appendChild(s);", CLEAN_CSS)
        except Exception:
            pass
    if opts.get("wait"):
        end = time.time() + 10
        while time.time() < end:
            try:
                if driver.execute_script("return !!document.querySelector(arguments[0])", opts["wait"]):
                    break
            except Exception:
                break
            time.sleep(0.3)
    if opts.get("hide"):
        try:
            driver.execute_script("var s=document.createElement('style');s.textContent=arguments[0]+'{display:none!important}';document.head.appendChild(s);", opts["hide"])
        except Exception:
            pass
    if scroll:  # trigger lazy-loaded images before measuring the document
        y = 0
        end = time.time() + 25
        while y < MAX_FULL_HEIGHT and time.time() < end:  # page may grow while lazy content loads
            height = _page_height(driver)
            if y >= height:
                break
            driver.execute_script("window.scrollTo(0, arguments[0])", y)
            time.sleep(0.12)
            y += 700
        time.sleep(0.4)
        driver.execute_script("window.scrollTo(0, 0)")
    time.sleep(0.5 + opts["delay"])


def _page_height(driver):
    """Real document height; also handles sites whose content lives in an inner scrolling container."""
    return int(driver.execute_script("""
        var h = Math.max(document.body ? document.body.scrollHeight : 0, document.documentElement.scrollHeight, 0);
        if (h <= window.innerHeight + 5) {
            var all = document.querySelectorAll('body *'), best = h;
            for (var i = 0; i < all.length && i < 4000; i++) {
                var e = all[i], st = getComputedStyle(e);
                if ((st.overflowY === 'auto' || st.overflowY === 'scroll') && e.scrollHeight > e.clientHeight + 50
                    && e.clientHeight > window.innerHeight * 0.6 && e.scrollHeight > best) {
                    best = e.scrollHeight;
                    e.setAttribute('data-ws-scroller', '1');
                }
            }
            h = best;
        }
        return h;
    """) or 0)


def _expand_scrollers(driver):
    """Let an inner scroll container grow to its full height so it can be captured."""
    driver.execute_script("""
        document.querySelectorAll('[data-ws-scroller]').forEach(function (e) {
            e.style.setProperty('height', 'auto', 'important');
            e.style.setProperty('max-height', 'none', 'important');
            e.style.setProperty('overflow', 'visible', 'important');
        });
        document.documentElement.style.setProperty('height', 'auto', 'important');
        document.body.style.setProperty('height', 'auto', 'important');
        document.body.style.setProperty('overflow', 'visible', 'important');
    """)


def _write(path, b64):
    with open(path, "wb") as stream:
        stream.write(base64.b64decode(b64))


def _capture_full(driver, output, opts, params):
    """Whole page as one long image. captureBeyondViewport crashes Chromium tabs on tall pages, so scroll
    the normal viewport down the page, grab one viewport per step and stitch the pieces with Pillow."""
    from io import BytesIO
    from PIL import Image
    _expand_scrollers(driver)
    time.sleep(0.4)
    view_w, view_h = driver.execute_script("return [window.innerWidth, window.innerHeight]")
    height = min(max(1, _page_height(driver)), MAX_FULL_HEIGHT)
    scale = float(opts["scale"])
    if view_w * height * scale * scale > MAX_PIXELS:
        scale = max(0.25, (MAX_PIXELS / (view_w * height)) ** 0.5)
        driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
            "width": view_w, "height": view_h, "deviceScaleFactor": scale, "mobile": bool(opts["mobile"] or opts.get("tablet"))})
    canvas = None
    y = 0
    while y < height:
        driver.execute_script("window.scrollTo(0, arguments[0])", y)
        time.sleep(0.15)
        at = float(driver.execute_script("return window.scrollY") or 0)
        shot = {"format": "png", "fromSurface": True}
        data = base64.b64decode(driver.execute_cdp_cmd("Page.captureScreenshot", shot)["data"])
        with Image.open(BytesIO(data)) as img:
            img = img.convert("RGB")
            if canvas is None:
                canvas = Image.new("RGB", (img.width, max(1, round(height * img.height / view_h))), "white")
            ratio = img.height / view_h
            canvas.paste(img, (0, round(at * ratio)))
        y += view_h
    fmt = opts["format"]
    if fmt == "jpg":
        if canvas.width > 65500 or canvas.height > 65500:
            fmt = "png"
        else:
            canvas.save(output, "JPEG", quality=90)
            return True
    if fmt == "webp":
        if canvas.width > 16383 or canvas.height > 16383:
            fmt = "png"
        else:
            canvas.save(output, "WEBP", quality=90)
            return True
    canvas.save(output, "PNG", optimize=False)
    return True


def _capture(url, output, opts):
    """Returns (title, final_url). Output type depends on opts['format']."""
    driver = None
    try:
        _validate_public_url(url)
        driver = _create_driver(opts)
        _emulate(driver, opts)
        try:
            driver.get(url)
        except Exception as exc:
            if "timeout" not in str(exc).lower():  # a timeout can still leave a rendered page
                raise
        final = driver.current_url
        if final != url:
            _validate_public_url(final)  # a redirect must not lead to a private address
        fmt = opts["format"]
        if _blocked(driver):  # give a JS challenge time to pass on its own
            for _ in range(24):
                time.sleep(1)
                if not _blocked(driver):
                    break
            else:
                raise ValueError("The Website Blocked The Automated Browser (Bot Protection / Cloudflare). Try Another Site.")
        _wait_for_page(driver, opts, scroll=opts["full"] or fmt == "pdf")
        title = (driver.title or "").strip()[:100]

        if fmt == "pdf":
            data = driver.execute_cdp_cmd("Page.printToPDF", {"printBackground": True, "preferCSSPageSize": False,
                                                              "paperWidth": 8.27, "paperHeight": 11.69})
            _write(output, data["data"])
            return title, final

        params = {"format": {"jpg": "jpeg", "webp": "webp"}.get(fmt, "png"), "fromSurface": True}
        if fmt in ("jpg", "webp"):
            params["quality"] = 92
        if opts["selector"]:
            rect = driver.execute_script(
                "var e=document.querySelector(arguments[0]); if(!e) return null; e.scrollIntoView({block:'center'});"
                "var r=e.getBoundingClientRect(); return {x:r.left+window.scrollX,y:r.top+window.scrollY,w:r.width,h:r.height};",
                opts["selector"])
            if not rect or rect["w"] < 1 or rect["h"] < 1:
                raise ValueError("The Element Was Not Found On The Page.")
            params["captureBeyondViewport"] = True
            params["clip"] = {"x": rect["x"], "y": rect["y"], "width": min(rect["w"], MAX_FULL_WIDTH),
                              "height": min(rect["h"], MAX_FULL_HEIGHT), "scale": 1}
        elif opts["full"]:
            _capture_full(driver, output, opts, params)
            return title, final
        _write(output, driver.execute_cdp_cmd("Page.captureScreenshot", params)["data"])
        return title, final
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception:
                pass
            shutil.rmtree(getattr(driver, "_ss_profile", ""), ignore_errors=True)


async def _run(event, text, force=None):
    db = event.client.DB
    url, opts = parse_args(text, _defaults(db), force)
    if not url or not text.strip():
        return await event.edit(client.getstrings(STRINGS)["usage"])
    if len(url) > 2048:
        return await event.edit(client.getstrings(STRINGS)["invsite"].format("URL Is Too Long"))
    await event.edit(client.getstrings(STRINGS)["wait"])
    ext = {"pdf": "pdf", "jpg": "jpg", "webp": "webp"}.get(opts["format"], "png")
    output = os.path.join(event.client.PATH, f"SCREENSHOT-{secrets.token_hex(8)}.{ext}")
    started = time.time()
    try:
        async with _CAPTURE_LOCK:
            try:
                title, final = await asyncio.to_thread(_capture, url, output, opts)
            except Exception as exc:
                if "crash" not in str(exc).lower() or opts["scale"] <= 1:
                    raise
                opts["scale"] = 1  # tab ran out of memory: retry once at 1x
                title, final = await asyncio.to_thread(_capture, url, output, opts)
        kind = "PDF" if ext == "pdf" else ("Element" if opts["selector"] else ("Full Page" if opts["full"] else "Viewport"))
        if opts["mobile"]:
            kind += " · Mobile"
        elif opts["tablet"]:
            kind += " · Tablet"
        if opts["dark"]:
            kind += " · Dark"
        caption = client.getstrings(STRINGS)["screensite"].format(final, title.replace("`", "'") or "-", kind, round(time.time() - started, 1))
        as_photo = opts["photo"] and ext != "pdf" and os.path.getsize(output) < 9_000_000
        try:
            await event.client.send_file(event.chat_id, output, force_document=not as_photo, caption=caption)
        except Exception:
            if not as_photo:
                raise
            await event.client.send_file(event.chat_id, output, force_document=True, caption=caption)
        await event.delete()
    except Exception as exc:
        client.LOGS.warning("Screenshot failed for %s: %s", url, str(exc)[:800])
        await event.edit(client.getstrings(STRINGS)["invsite"].format(_clean_error(exc).replace("`", "'")))
    finally:
        try:
            if os.path.exists(output):
                os.remove(output)
        except OSError:
            pass


# ---- commands ------------------------------------------------------------------------
@client.Command(command=r"WebShot(Full)?\s+(.*)", limitCmd=10)
async def takeshot(event):
    full = bool(event.pattern_match.group(1))  # command regex is case-insensitive
    await _run(event, event.pattern_match.group(2).strip(), {"full": True} if full else None)


@client.Command(command=r"WebShotMobile (.*)", limitCmd=10)
async def shotmobile(event):
    await _run(event, event.pattern_match.group(1).strip(), {"mobile": True})


@client.Command(command=r"WebShotPDF (.*)", limitCmd=10)
async def shotpdf(event):
    await _run(event, event.pattern_match.group(1).strip(), {"format": "pdf"})


@client.Command(command=r"WebShotElement (\S+) (.+)", limitCmd=10)
async def shotelement(event):
    selector = event.pattern_match.group(2).strip()
    await _run(event, shlex.quote(event.pattern_match.group(1)), {"selector": selector})


@client.Command(command=r"WebShotSet (\w+) (\S+)")
async def shotset(event):
    key, value = event.pattern_match.group(1).lower(), event.pattern_match.group(2).lower()
    ok = False
    if key in LIMITS and value.replace(".", "", 1).isdigit():
        low, high = LIMITS[key]
        value = max(low, min(high, float(value) if key == "scale" else int(float(value))))
        ok = True
    elif key == "format" and value in ("png", "jpg", "jpeg", "webp"):
        value, ok = ("jpg" if value == "jpeg" else value), True
    elif key == "mode" and value in ("document", "photo"):
        ok = True
    elif key in ("dark", "clean") and value in ("on", "off"):
        ok = True
    if not ok:
        return await event.edit(client.getstrings(STRINGS)["badset"])
    saved = _defaults(event.client.DB)
    saved[key] = value
    event.client.DB.set_key("SS_DEFAULTS", saved)
    await event.edit(client.getstrings(STRINGS)["set"].format(key, value))


@client.Command(command="WebShotInfo")
async def shotinfo(event):
    d = _defaults(event.client.DB)
    lines = ["**֍ Screenshot Defaults**\n"] + [f"• **{k}:** `{v}`" for k, v in d.items()]
    lines.append("\n**֍ Options:** `mobile` `tablet` `dark` `clean` `full` `photo` `jpg` `webp` `pdf` `hide=css` `wait=css` `w=1280` `h=720` `scale=2` `delay=3` `sel=#id`")
    lines.append("**֍ Example:** `WebShot example.com mobile dark full scale=2`")
    await event.edit("\n".join(lines))


@client.Command(command="WebShotReset")
async def shotreset(event):
    event.client.DB.del_key("SS_DEFAULTS")
    await event.edit(client.getstrings(STRINGS)["reset"])


@client.Command(command="WebShotDebug")
async def shotdebug(event):
    await event.edit("**֍ Testing The Browser...**")
    binary = os.getenv("CHROME_BIN") or shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
    driver_path = os.getenv("CHROMEDRIVER") or shutil.which("chromedriver")
    lines = ["**֍ Screenshot Self-test**\n",
             f"**֍ Browser:** `{binary or 'NOT FOUND'}`",
             f"**֍ Driver:** `{driver_path or 'Not Set (Selenium Manager)'}`"]

    def test():
        opts = {"width": 800, "height": 600, "scale": 1, "mobile": False, "tablet": False, "dark": False}
        driver = _create_driver(opts)
        try:
            version = driver.capabilities.get("browserVersion")
            driver.get("data:text/html,<h1>ok</h1>")
            return version, driver.execute_script("return document.body.innerText")
        finally:
            driver.quit()
            shutil.rmtree(getattr(driver, "_ss_profile", ""), ignore_errors=True)
    try:
        async with _CAPTURE_LOCK:
            version, body = await asyncio.wait_for(asyncio.to_thread(test), 90)
        lines.append(f"**֍ Chrome:** `{version}`")
        lines.append("**֍ Result:** ✅ Browser Works" if body == "ok" else f"**֍ Result:** ⚠️ Unexpected Page `{body}`")
    except Exception as exc:
        lines.append("**֍ Result:** ❌ `" + (_clean_error(exc) if not isinstance(exc, asyncio.TimeoutError) else "timeout") + "`")
    await event.edit("\n".join(lines)[:4000])
