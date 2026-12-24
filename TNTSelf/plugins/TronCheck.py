from TNTSelf import client
import datetime
import hashlib

__NAME__ = "Tron Checker"
__INFO__ = {
    "Help": "Check Tron Transaction Or Address Status!",
    "Commands": {
        "{CMD}CTron <Hash>": {
            "Help": "Check Tron Transaction Status",
            "Input": {"<Hash>": "Transaction Hash (64 Hex Characters)"}
        },
        "{CMD}TronAddr <Address>": {
            "Help": "Check Tron Wallet Status With TRX And TRC20 Balances",
            "Input": {"<Address>": "Wallet Address Starting With T"}
        },
        "{CMD}TronPrice": {
            "Help": "To Get The Current TRX Price"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "trx_status": "**{STR} Transaction:** `{hash}`\n**֍ Status:** `{status}`\n**֍ Type:** `{type}`\n**֍ Time:** `{time}`\n**֍ From:** `{owner}`\n**֍ To:** `{to}`\n**֍ Amount:** `{amount}`\n**֍ Fee:** `{fee}` TRX\n**֍ Block:** `{block}`",
    "trx_not_found": "**֍ Transaction Not Found.**",
    "addr_status": "**{STR} Address:** `{}`\n**֍ Balance:** `{}` TRX{}\n**֍ Bandwidth Free Left:** `{}`\n**֍ Created:** `{}`",
    "tokens": "\n\n**֍ TRC20 Tokens:**\n{}",
    "addr_not_found": "**֍ Address Not Found Or Not Activated Yet.**",
    "missing_input": "**֍ Please Provide A Valid `{}`.**",
    "price": "**{STR} TRX Price:** `${}`\n**֍ 24h Change:** `{}%`",
    "error": "**֍ Request Failed: `{}`**",
}

TRON_API_URL = "https://api.trongrid.io/v1"
NODE_URL = "https://api.trongrid.io/wallet"
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def valid_address(address):
    """Check a base58 Tron address (prefix 0x41, 4-byte double-SHA256 checksum)."""
    if len(address) != 34 or not address.startswith("T"):
        return False
    number = 0
    for char in address:
        if char not in ALPHABET:
            return False
        number = number * 58 + ALPHABET.index(char)
    raw = number.to_bytes(25, "big")
    return raw[0] == 0x41 and hashlib.sha256(hashlib.sha256(raw[:21]).digest()).digest()[:4] == raw[21:]


def hex_to_base58(hexaddr):
    raw = bytes.fromhex(hexaddr)
    if len(raw) != 21:
        return hexaddr
    full = raw + hashlib.sha256(hashlib.sha256(raw).digest()).digest()[:4]
    number = int.from_bytes(full, "big")
    out = ""
    while number:
        number, rest = divmod(number, 58)
        out = ALPHABET[rest] + out
    return out


def when(ms):
    if not ms:
        return "Unknown"
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def decode_trc20(data):
    """Return (to_address, raw_amount) from a TRC20 transfer(address,uint256) call, else None."""
    if not data.startswith("a9059cbb") or len(data) < 8 + 128:
        return None
    return hex_to_base58("41" + data[8 + 24:8 + 64]), int(data[8 + 64:8 + 128], 16)


@client.Command(command="CTron (.*)")
async def checktrontransaction(event):
    await event.edit(client.STRINGS["wait"])
    txid = event.pattern_match.group(1).strip()
    if len(txid) != 64 or any(char not in "0123456789abcdefABCDEF" for char in txid):
        return await event.edit(client.getstrings(STRINGS)["missing_input"].format("Transaction Hash"))
    try:
        tx = await client.functions.request(f"{NODE_URL}/gettransactionbyid", post=True, json={"value": txid}, re_json=True)
        info = await client.functions.request(f"{NODE_URL}/gettransactioninfobyid", post=True, json={"value": txid}, re_json=True)
    except Exception as exc:
        return await event.edit(client.getstrings(STRINGS)["error"].format(type(exc).__name__))
    if not tx or "raw_data" not in tx:
        return await event.edit(client.getstrings(STRINGS)["trx_not_found"])
    contract = tx["raw_data"]["contract"][0]
    value = contract["parameter"]["value"]
    result = (tx.get("ret") or [{}])[0].get("contractRet") or ("SUCCESS" if info else "PENDING")
    status = {"SUCCESS": "✅ SUCCESS", "PENDING": "⏳ PENDING"}.get(result, f"❌ {result}")
    owner = hex_to_base58(value["owner_address"]) if value.get("owner_address") else "Unknown"
    to, amount = (hex_to_base58(value["to_address"]) if value.get("to_address") else "-"), "-"
    if "amount" in value:
        amount = f"{value['amount'] / 1_000_000:,.6f} TRX"
    elif contract["type"] == "TriggerSmartContract":
        decoded = decode_trc20(value.get("data", ""))
        to = decoded[0] if decoded else hex_to_base58(value.get("contract_address", "")) if value.get("contract_address") else "-"
        amount = f"{decoded[1]} (Raw TRC20 Units)" if decoded else "Contract Call"
    fee = (info or {}).get("fee", 0) / 1_000_000
    await event.edit(client.getstrings(STRINGS)["trx_status"].format(
        hash=txid, status=status, type=contract["type"], time=when(tx["raw_data"].get("timestamp")),
        owner=owner, to=to, amount=amount, fee=f"{fee:g}", block=(info or {}).get("blockNumber", "pending")))


@client.Command(command="TronAddr (.*)")
async def check_tron_address(event):
    await event.edit(client.STRINGS["wait"])
    address = event.pattern_match.group(1).strip()
    if not valid_address(address):
        return await event.edit(client.getstrings(STRINGS)["missing_input"].format("Tron Address"))
    try:
        response = await client.functions.request(f"{TRON_API_URL}/accounts/{address}", re_json=True)
    except Exception as exc:
        return await event.edit(client.getstrings(STRINGS)["error"].format(type(exc).__name__))
    if not response.get("data"):
        return await event.edit(client.getstrings(STRINGS)["addr_not_found"])
    account = response["data"][0]
    balance = account.get("balance", 0) / 1_000_000
    rows = []
    for token in (account.get("trc20") or [])[:10]:
        for contract, raw in token.items():
            rows.append(f"• `{contract[:6]}…{contract[-4:]}`: `{raw}` Raw Units")
    tokens = client.getstrings(STRINGS)["tokens"].format("\n".join(rows)) if rows else ""
    free = account.get("free_net_usage", 0)
    created = when(account.get("create_time"))
    await event.edit(client.getstrings(STRINGS)["addr_status"].format(address, f"{balance:,.6f}", tokens, max(0, 600 - free), created))


@client.Command(command="TronPrice")
async def tronprice(event):
    await event.edit(client.STRINGS["wait"])
    try:
        data = await client.functions.request(
            "https://api.coingecko.com/api/v3/simple/price?ids=tron&vs_currencies=usd&include_24hr_change=true", re_json=True)
        price, change = data["tron"]["usd"], data["tron"].get("usd_24h_change", 0)
    except Exception as exc:
        return await event.edit(client.getstrings(STRINGS)["error"].format(type(exc).__name__))
    await event.edit(client.getstrings(STRINGS)["price"].format(f"{price:.5f}", f"{change:+.2f}"))
