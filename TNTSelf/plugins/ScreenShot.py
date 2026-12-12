from TNTSelf import client
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
import asyncio
import base64
import ipaddress
import os
import secrets
import shutil
import socket
import time
from urllib.parse import urlsplit


__NAME__ = "Screen Shot"
__INFO__ = {
    "Help": "Capture standard or full-page high-resolution screenshots of public websites.",
    "Help_fa": "گرفتن اسکرین‌شات معمولی یا تمام‌صفحه با وضوح بالا از وب‌سایت‌های عمومی.",
    "Commands": {
        "{CMD}SSite <URL>": {
            "Help": "Capture the visible browser viewport.",
            "Help_fa": "ثبت تصویر از بخش قابل‌مشاهده صفحه.",
            "Input": {"<URL>": "Website address, with or without https://"},
        },
        "{CMD}SSiteFull <URL>": {
            "Help": "Capture the complete page at high resolution, including content below the fold.",
            "Help_fa": "ثبت تصویر کامل صفحه با وضوح بالا، حتی بخش‌های پایین صفحه.",
            "Input": {"<URL>": "Website address, with or without https://"},
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "screensite": "**{STR} Screenshot captured successfully!**\n\n**{STR} Site:** ( `{}` )",
    "invsite": "**{STR} Could not capture this website:**\n\n`{}`",
    "wait": "⏳ **Opening the website and capturing the page...**",
    "too_large": "⚠️ This page is too large to capture safely.",
}
_CAPTURE_LOCK = asyncio.Semaphore(1)
VIEWPORT_WIDTH = 1920
VIEWPORT_HEIGHT = 1080
MAX_FULL_WIDTH = 8192
MAX_FULL_HEIGHT = 24000
MAX_PIXELS = 85000000


def _validate_public_url(url):
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Only public HTTP/HTTPS websites are supported.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not supported.")
    host = parsed.hostname
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    records = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    addresses = {record[4][0].split("%", 1)[0] for record in records}
    if not addresses:
        raise ValueError("The website host could not be resolved.")
    for address in addresses:
        if not ipaddress.ip_address(address).is_global:
            raise ValueError("Private and local network addresses are blocked.")
    return url


def _create_driver():
    options = Options()
    binary = os.getenv("CHROME_BIN") or shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
    if binary:
        options.binary_location = binary
    for argument in (
        "--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu",
        "--hide-scrollbars", "--disable-extensions", "--disable-background-networking",
        "--disable-sync", "--disable-default-apps", "--no-first-run",
        "--force-color-profile=srgb", "--font-render-hinting=none",
    ):
        options.add_argument(argument)
    options.add_argument(f"--window-size={VIEWPORT_WIDTH},{VIEWPORT_HEIGHT}")
    options.add_argument("--force-device-scale-factor=2")
    options.page_load_strategy = "eager"
    driver_path = os.getenv("CHROMEDRIVER") or shutil.which("chromedriver")
    service = Service(executable_path=driver_path) if driver_path else Service()
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(45)
    driver.set_script_timeout(20)
    return driver


def _wait_for_page(driver):
    deadline = time.time() + 20
    while time.time() < deadline:
        try:
            state = driver.execute_script("return document.readyState")
            if state in ("interactive", "complete"):
                break
        except Exception:
            break
        time.sleep(0.25)
    # Trigger lazy-loaded images and sections before measuring the document.
    height = driver.execute_script("return Math.max(document.body.scrollHeight, document.documentElement.scrollHeight)")
    for y in range(0, min(int(height), 18000), 900):
        driver.execute_script("window.scrollTo(0, arguments[0])", y)
        time.sleep(0.12)
    driver.execute_script("window.scrollTo(0, 0)")
    time.sleep(0.5)


def _capture(url, output, full_page):
    driver = None
    try:
        _validate_public_url(url)
        driver = _create_driver()
        try:
            driver.get(url)
        except Exception as exc:
            # Selenium can report a timeout even after the page has rendered.
            if "timeout" not in str(exc).lower():
                raise
        _wait_for_page(driver)

        if not full_page:
            driver.set_window_size(VIEWPORT_WIDTH, VIEWPORT_HEIGHT)
            driver.save_screenshot(output)
            return

        metrics = driver.execute_cdp_cmd("Page.getLayoutMetrics", {})
        size = metrics.get("cssContentSize") or metrics.get("contentSize") or {}
        width = max(1, int(size.get("width", VIEWPORT_WIDTH)))
        height = max(1, int(size.get("height", VIEWPORT_HEIGHT)))
        width = min(width, MAX_FULL_WIDTH)
        height = min(height, MAX_FULL_HEIGHT)
        pixels = width * height
        if pixels > MAX_PIXELS:
            height = max(1, MAX_PIXELS // width)
        scale = min(2.0, max(1.0, (MAX_PIXELS / max(1, width * height)) ** 0.5))
        driver.execute_cdp_cmd("Page.enable", {})
        shot = driver.execute_cdp_cmd("Page.captureScreenshot", {
            "format": "png",
            "fromSurface": True,
            "captureBeyondViewport": True,
            "clip": {"x": 0, "y": 0, "width": width, "height": height, "scale": scale},
        })
        with open(output, "wb") as stream:
            stream.write(base64.b64decode(shot["data"]))
    finally:
        if driver is not None:
            try:
                driver.quit()
            except Exception:
                pass


@client.Command(command=r"SSite(Full | )(.*)", limitCmd=60)
async def takeshot(event):
    raw_url = event.pattern_match.group(2).strip()
    if not raw_url:
        return await event.edit("Send a website URL after SSite or SSiteFull.")
    url = raw_url if raw_url.startswith(("http://", "https://")) else "https://" + raw_url
    if len(url) > 2048:
        return await event.edit(client.getstrings(STRINGS)["invsite"].format("URL is too long"))
    full_page = "Full" in event.pattern_match.group(1)
    await event.edit(client.getstrings(STRINGS)["wait"])
    token = secrets.token_hex(8)
    output = os.path.join(event.client.PATH, f"SCREENSHOT-{token}.png")
    try:
        async with _CAPTURE_LOCK:
            await asyncio.to_thread(_capture, url, output, full_page)
        caption = client.getstrings(STRINGS)["screensite"].format("Full-page " if full_page else "", url)
        await event.client.send_file(event.chat_id, output, force_document=True, caption=caption)
        await event.delete()
    except Exception as exc:
        client.LOGS.warning("Screenshot failed for %s: %s", url, type(exc).__name__)
        await event.edit(client.getstrings(STRINGS)["invsite"].format(str(exc)[-500:] or type(exc).__name__))
    finally:
        try:
            if os.path.exists(output):
                os.remove(output)
        except OSError:
            pass
