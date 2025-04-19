from TNTSelf import client
import requests
from bs4 import BeautifulSoup

__INFO__ = {
    "Category": "Tools",
    "Name": "Currency Price",
    "Info": {
        "Help": "To Get Currency Prices!",
        "Commands": {
            "{CMD}SCurrency": {
                "Help": "To Get Prices",
            },
            "{CMD}SOCurrency": {
                "Help": "To Get Other Prices",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "currency": "**{STR} The Currency Prices:**\n\n",
    "currencyminor": "**{STR} The Other Currency Prices:**\n\n",
}

def get_currency(minor=False):
    if minor:
        LINK = "https://www.tgju.org/currency-minor"
    else:
        LINK = "https://www.tgju.org/currency"
    response = requests.get(LINK)
    html_code = response.text
    soup = BeautifulSoup(html_code, "html.parser")
    currency_data = {}
    table_rows = soup.find_all("tr")
    count = 0
    for row in table_rows:
        if "data-market-nameslug" in row.attrs:
            market_slug = row["data-market-nameslug"].replace("price_", "")
            currency_info = {}
            currency_name_element = row.find("th")
            if currency_name_element:
                currency_name_with_flag = currency_name_element.text.strip()
                currency_name_fa = currency_name_with_flag.split("</span>")[-1].strip()
                currency_info["name_fa"] = currency_name_fa
                currency_info["name_en"] = market_slug.upper().replace("_", " ")
            price_element = row.find("td", class_="nf")
            if price_element:
                currency_info["price"] = price_element.text.strip().replace(",", "")
            currency_data[market_slug] = currency_info
            count += 1
            if count >= 100:
                return currency_data
    return currency_data

@client.Command(command="S(Currency|OCurrency)")
async def getcurrency(event):
    await event.edit(client.STRINGS["wait"])
    curtype = event.pattern_match.group(1).lower()
    if curtype == "currency":
        allcurrency = get_currency()
        text = client.getstrings(STRINGS)["currency"]
    else:
        allcurrency = get_currency(minor=True)
        text = client.getstrings(STRINGS)["currencyminor"]
    sourcetext = "**• {} -** ( `{}` ) : [ **﷼** `{:,}` ]\n"
    for currency in allcurrency:
        name = allcurrency[currency]["name_fa"]
        namad = allcurrency[currency]["name_en"]
        if namad == "DOLLAR RL": namad = "USD"
        price = allcurrency[currency]["price"]
        text += sourcetext.format(name, namad, int(price))
    await event.edit(text)