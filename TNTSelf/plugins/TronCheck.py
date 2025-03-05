from TNTSelf import client
import requests

__INFO__ = {
    "Category": "Usage",
    "Name": "Tron Checker",
    "Info": {
        "Help": "Check Tron Transaction Or Address Status!",
        "Commands": {
            "{CMD}CTron": {
                "Help": "Check Tron Transaction Status",
            },
            "{CMD}TronAddr": {
                "Help": "Check Tron Wallet Status",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "trx_status": "**Transaction Status:** `{}`\n**Amount:** `{}` TRX",
    "trx_not_found": "❌ Transaction not found.",
    "addr_status": "**Address:** `{}`\n**Balance:** `{}` TRX",
    "addr_not_found": "❌ Address not found.",
    "missing_input": "❌ Please provide a valid `{}`.",
}

TRON_API_URL = "https://api.trongrid.io/v1"

@client.Command(command="CTron (.*)")
async def checktrontransaction(event):
    args = event.pattern_match.group(1)
    if not args:
        return await event.edit(STRINGS["missing_input"].format("Transaction Hash"))
    url = f"{TRON_API_URL}/transactions/{args}"
    response = requests.get(url).json()

    if "data" in response and response["data"]:
        tx = response["data"][0]
        status = "✅ SUCCESS" if tx["ret"][0]["contractRet"] == "SUCCESS" else "❌ FAILED"
        amount = tx['raw_data']['contract'][0]['parameter']['value'].get('amount', 'Unknown') / 1_000_000
        text = STRINGS["trx_status"].format(status, amount)
    else:
        text = STRINGS["trx_not_found"]

    await event.edit(text)


@client.Command(command="TronAddr (.*)")
async def check_tron_address(event):
    args = event.pattern_match.group(1)
    if not args:
        return await event.edit(STRINGS["missing_input"].format("Tron Address"))

    url = f"{TRON_API_URL}/accounts/{args}"
    response = requests.get(url).json()

    if "data" in response and response["data"]:
        acc = response["data"][0]
        balance = acc.get("balance", 0) / 1_000_000  # Convert to TRX
        text = STRINGS["addr_status"].format(args, balance)
    else:
        text = STRINGS["addr_not_found"]

    await event.edit(text)