from TNTSelf import client
import requests
from bs4 import BeautifulSoup

__INFO__ = {
    "Category": "Tools",
    "Name": "Gold Price",
    "Info": {
        "Help": "To Get Gold Prices!",
        "Commands": {
            "{CMD}SGold": {
                "Help": "To Get Prices",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "gold": "**{STR} The Gold Prices:**\n\n",
}

def get_gold():
    LINK = "https://www.tgju.org/gold-chart"
    response = requests.get(LINK)
    html_code = response.text
    soup = BeautifulSoup(html_code, "html.parser")
    gold_data = {}
    table_rows = soup.find_all("tr")
    count = 0
    for row in table_rows:
        if "data-market-nameslug" in row.attrs:
            market_slug = row["data-market-nameslug"].replace("price_", "")
            gold_info = {}
            gold_name_element = row.find("th")
            if gold_name_element:
                gold_name_with_flag = gold_name_element.text.strip()
                gold_name_fa = gold_name_with_flag.split("</span>")[-1].strip()
                gold_info["name_fa"] = gold_name_fa
                gold_info["name_en"] = market_slug.upper().replace("_", " ")
            price_element = row.find("td", class_="nf")
            if price_element:
                gold_info["price"] = price_element.text.strip().replace(",", "")
            gold_data[market_slug] = gold_info
            count += 1
            if count >= 100:
                return gold_data
    return gold_data

@client.Command(command="SGold")
async def getgold(event):
    await event.edit(client.STRINGS["wait"])
    allgold = get_gold()
    text = client.getstrings(STRINGS)["gold"]
    sourcetext = "**• {} -** ( `{}` ) : [ **﷼** `{:,}` ]\n"
    for gold in allgold:
        name = allgold[gold]["name_fa"]
        namad = allgold[gold]["name_en"]
        if namad == "DOLLAR_RL": namad = "USD"
        price = allgold[gold]["price"]
        text += sourcetext.format(name, namad, int(price))
    await event.edit(text)