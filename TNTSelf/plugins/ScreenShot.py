from TNTSelf import client
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import secrets
import os

__NAME__ = "Screen Shot"
__INFO__ = {
    "Help": "To Take ScreenShots From Sites!",
    "Commands": {
        "{CMD}SSite <Site>": {
            "Help": "To Take ScreenShot",
            "Input": {
                "<Key>": "Site Url"
            },
        },
        "{CMD}SSiteFull <Site>": {
            "Help": "To Take Full ScreenShot",
            "Input": {
                "<Key>": "Site Url"
            },
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "screensite": "**{STR} The {}ScreenShot Taken Successfully!**\n\n**{STR} Site:** ( `{}` )",
    "invsite": "**{STR} The Site Link** ( `{}` ) **Is Invalid!**\n\n**{STR} Error:** ( `{}` )",
}
    
def takesshot(url, output):
    chrome_options = Options()
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    unique_dir = f"/tmp/selenium-profile-{secrets.token_hex(nbytes=5)}"
    chrome_options.add_argument(f"--user-data-dir={unique_dir}")
    driver = webdriver.Chrome(options=chrome_options)
    driver.get(url)
    driver.save_screenshot(output)
    driver.quit()
    
def takefullsshot(url, output):
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument(f"--user-data-dir={tempfile.mkdtemp()}")
    driver = webdriver.Chrome(options=chrome_options)
    driver.get(url)
    original_size = driver.get_window_size()
    required_width = driver.execute_script("return document.body.parentNode.scrollWidth")
    required_height = driver.execute_script("return document.body.parentNode.scrollHeight")
    driver.set_window_size(required_width, required_height)
    driver.save_screenshot(output)
    driver.set_window_size(original_size["width"], original_size["height"])
    driver.quit()

@client.Command(command="SSite(Full | )(.*)", limitCmd=60)
async def takeshot(event):
    await event.edit(client.STRINGS["wait"])
    event.client.loop.create_task(takescreenshot(event))
    
async def takescreenshot(event):
    sctype = event.pattern_match.group(1).title()
    url = event.pattern_match.group(2)
    try:
        token = secrets.token_hex(nbytes=5)
        output = event.client.PATH + f"SHOT-{token}.png"
        if "Full" in sctype:
            takefullsshot(url, output)
        else:
            takesshot(url, output)
        caption = client.getstrings(STRINGS)["screensite"].format(sctype, url)
        await event.client.send_file(event.chat_id, output, force_document=True, caption=caption)
        await event.delete()
        os.remove(output)
    except Exception as error:
        await event.edit(client.getstrings(STRINGS)["invsite"].format(url, error))