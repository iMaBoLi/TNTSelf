import requests
from bs4 import BeautifulSoup
from urllib.parse import quote
import json

def search_pinterest(query):
    fquery = quote(query, safe="")
    url = f"https://www.pinterest.com/search/pins/?rs=typed&q={fquery}"
    headers = {
        "User-Agent": client.UAGS()
    }
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, "html.parser")
    script_tag = soup.find("script", id="__PWS_INITIAL_PROPS__")
    if script_tag:
        result = json.loads(script_tag.string)
        pins = result.get("initialReduxState", {}).get("pins", {})
        return pins
    else:
        return {}
        
def get_pinterest(pinid):
    url = f"https://www.pinterest.com/pin/{pinid}"
    headers = {
        "User-Agent": client.UAGS()
    }
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, "html.parser")
    script_tag = soup.find("script", {"data-relay-response": "true", "type": "application/json"})
    if script_tag:
        result = json.loads(script_tag.string)
        image = result.get("response", {})\
            .get("data", {})\
            .get("v3GetPinQuery", {})\
            .get("data", {})\
            .get("images", {})\
            .get("url", None)
        return image
    else:
        return None