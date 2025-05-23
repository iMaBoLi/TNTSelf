from TNTSelf import client
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import base64
import secrets
import os

__NAME__ = "Screen Shot"
__INFO__ = {
    "Help": "To Take Full Page Screen Shot From Sites!",
    "Commands": {
        "{CMD}SSite <Site>": {
            "Help": "To Take ScreenShot",
            "Input": {
                "<Key>": "Site Url"
            },
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "screensite": "**{STR} The ScreenShot Taken Successfully!**\n\n**{STR} Site:** ( `{}` )",
    "invsite": "**{STR} The Site Link** ( `{}` ) **Is Invalid!**\n\n**{STR} Error:** ( `{}` )",
}

def fullpage_screenshot(url, output):
    opts = Options()
    opts.add_argument('--headless')
    opts.add_argument('--disable-gpu')
    opts.add_argument('--hide-scrollbars')
    opts.add_argument('--force-device-scale-factor=3')
    opts.add_argument('--window-size=3840,2160')

    driver = webdriver.Chrome(options=opts)
    driver.get(url)

    driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
        "width": 3840,
        "height": 2160,
        "deviceScaleFactor": 3,
        "mobile": False
    })

    screenshot = driver.execute_cdp_cmd("Page.captureScreenshot", {
        "format": "png",
        "captureBeyondViewport": True,
        "fromSurface": True
    })

    with open(output, "wb") as f:
        f.write(base64.b64decode(screenshot["data"]))
    driver.quit()

@client.Command(command="SSite (.*)", limitCmd=60)
async def takeshot(event):
    await event.edit(client.STRINGS["wait"])
    event.client.loop.create_task(takescreenshot(event))
    
async def takescreenshot(event):
    url = event.pattern_match.group(1)
    try:
        token = secrets.token_hex(nbytes=5)
        output = event.client.PATH + f"SHOT-{token}.png"
        fullpage_screenshot(url, output)
        caption = client.getstrings(STRINGS)["screensite"].format(url)
        await event.client.send_file(event.chat_id, output, force_document=True, caption=caption)
        await event.delete()
        os.remove(output)
    except Exception as error:
        await event.edit(client.getstrings(STRINGS)["invsite"].format(url, error))