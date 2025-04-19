from TNTSelf import client
import requests
from bs4 import BeautifulSoup

__INFO__ = {
    "Category": "Tools",
    "Name": "Coin Price",
    "Info": {
        "Help": "To Get Coin Prices!",
        "Commands": {
            "{CMD}SCoin": {
                "Help": "To Get Prices",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "coin": "**{STR} The Coin Prices:**\n\n",
}

def get_coin():
    LINK = "https://www.tgju.org/coin"
    response = requests.get(LINK)
    html_code = response.text
    soup = BeautifulSoup(html_code, "html.parser")
    coin_data = {}
    table_rows = soup.find_all("tr")
    count = 0
    for row in table_rows:
        if "data-market-nameslug" in row.attrs:
            market_slug = row["data-market-nameslug"].replace("price_", "")
            coin_info = {}
            coin_name_element = row.find("th")
            if coin_name_element:
                coin_name_with_flag = coin_name_element.text.strip()
                coin_name_fa = coin_name_with_flag.split("</span>")[-1].strip()
                coin_info["name_fa"] = coin_name_fa
                coin_info["name_en"] = market_slug.upper().replace("_", " ")
            price_element = row.find("td", class_="nf")
            if price_element:
                coin_info["price"] = price_element.text.strip().replace(",", "")
                coin_data[market_slug] = coin_info
                count += 1
                if count >= 100:
                    return coin_data
    return coin_data

@client.Command(command="SCoin")
async def getcoin(event):
    await event.edit(client.STRINGS["wait"])
    allcoin = get_coin()
    text = client.getstrings(STRINGS)["coin"]
    sourcetext = "**• {} -** ( `{}` ) : [ **﷼** `{:,}` ]\n"
    for coin in allcoin:
        name = allcoin[coin]["name_fa"]
        namad = allcoin[coin]["name_en"]
        price = allcoin[coin]["price"]
        text += sourcetext.format(name, namad, int(price))
    await event.edit(text)