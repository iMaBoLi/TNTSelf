import datetime
import hashlib
import re

from TNTSelf import client

__NAME__ = "Wallet Check"
__INFO__ = {
    "Help": "To Check Balance And Last 10 Transactions Of A Tron Or TON Wallet, Or One Tron Transaction!",
    "Commands": {
        "{CMD}TronWallet <Address>": {
            "Help": "To Get TRX Balance And The Last 10 Transactions Of A Tron Wallet",
            "Input": {"<Address>": "Tron Wallet Address Starting With T"}
        },
        "{CMD}TronTokenTxs <Address>": {
            "Help": "To Get The Last 10 TRC20 Token Transfers Of A Tron Wallet ( Like USDT )",
            "Input": {"<Address>": "Tron Wallet Address Starting With T"}
        },
        "{CMD}CTron <Hash>": {
            "Help": "To Get The Status Of A Tron Transaction",
            "Input": {"<Hash>": "Transaction Hash ( 64 Hex Characters )"}
        },
        "{CMD}TonWallet <Address>": {
            "Help": "To Get TON Balance And The Last 10 Transactions Of A TON Wallet",
            "Input": {"<Address>": "TON Wallet Address ( EQ..., UQ... Or Raw 0:... )"}
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "tron": "**{STR} Tron Wallet:** `{}`\n**{STR} Balance:** `{}` TRX\n\n**{STR} Last {} Transactions:**\n{}",
    "tokens": "**{STR} Last {} TRC20 Transfers Of** `{}`**:**\n\n{}",
    "ton": "**{STR} TON Wallet:** `{}`\n**{STR} Balance:** `{}` TON\n**{STR} State:** `{}`\n\n**{STR} Last {} Transactions:**\n{}",
    "trx_status": "**{STR} Transaction:** `{hash}`\n**֍ Status:** `{status}`\n**֍ Type:** `{type}`\n**֍ Time:** `{time}`\n**֍ From:** `{owner}`\n**֍ To:** `{to}`\n**֍ Amount:** `{amount}`\n**֍ Fee:** `{fee}` TRX\n**֍ Block:** `{block}`",
    "trx_not_found": "**֍ Transaction Not Found.**",
    "notx": "**֍ No Transactions Found.**",
    "badaddr": "**֍ Please Provide A Valid `{}`.**",
    "error": "**֍ Request Failed: `{}`**",
}

TRON_API = "https://api.trongrid.io/v1"
TRON_NODE = "https://api.trongrid.io/wallet"
TON_API = "https://toncenter.com/api/v2"
LIMIT = 10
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
        return "?"
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")


def short(address):
    address = str(address or "-")
    return address if len(address) <= 14 else f"{address[:6]}…{address[-5:]}"


def tron_row(number, tx, wallet):
    contract = (tx.get("raw_data", {}).get("contract") or [{}])[0]
    kind = contract.get("type", "?")
    value = contract.get("parameter", {}).get("value", {})
    status = (tx.get("ret") or [{}])[0].get("contractRet", "?")
    mark = "✅" if status == "SUCCESS" else "❌"
    line = f"**{number}.** {mark} `{kind.replace('Contract', '')}` · {when(tx.get('block_timestamp'))}"
    if "amount" in value and value.get("owner_address"):
        sender = hex_to_base58(value["owner_address"])
        target = hex_to_base58(value["to_address"]) if value.get("to_address") else "-"
        direction = "📤 Out" if sender == wallet else "📥 In"
        line += f"\n    {direction} `{value['amount'] / 1_000_000:,.6f}` TRX · {short(target if sender == wallet else sender)}"
    line += f"\n    `{tx.get('txID', '')[:16]}…`"
    return line


def decode_trc20(data):
    """Return (to_address, raw_amount) from a TRC20 transfer(address,uint256) call, else None."""
    if not data.startswith("a9059cbb") or len(data) < 8 + 128:
        return None
    return hex_to_base58("41" + data[8 + 24:8 + 64]), int(data[8 + 64:8 + 128], 16)


@client.Command(command=r"TronWallet (\S+)")
async def tronwallet(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    address = event.pattern_match.group(1).strip()
    if not valid_address(address):
        return await event.edit(strings["badaddr"].format("Tron Address"))
    try:
        account = await client.functions.request(f"{TRON_API}/accounts/{address}", re_json=True)
        txs = await client.functions.request(
            f"{TRON_API}/accounts/{address}/transactions?limit={LIMIT}&order_by=block_timestamp,desc", re_json=True)
    except Exception as exc:
        return await event.edit(strings["error"].format(type(exc).__name__))
    data = account.get("data") or []
    balance = data[0].get("balance", 0) / 1_000_000 if data else 0
    rows = [tron_row(i, tx, address) for i, tx in enumerate((txs.get("data") or [])[:LIMIT], 1)]
    await event.edit(strings["tron"].format(address, f"{balance:,.6f}", LIMIT, "\n".join(rows) or strings["notx"]))


@client.Command(command=r"TronTokenTxs (\S+)")
async def trontokentxs(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    address = event.pattern_match.group(1).strip()
    if not valid_address(address):
        return await event.edit(strings["badaddr"].format("Tron Address"))
    try:
        res = await client.functions.request(
            f"{TRON_API}/accounts/{address}/transactions/trc20?limit={LIMIT}&order_by=block_timestamp,desc", re_json=True)
    except Exception as exc:
        return await event.edit(strings["error"].format(type(exc).__name__))
    rows = []
    for i, tx in enumerate((res.get("data") or [])[:LIMIT], 1):
        info = tx.get("token_info") or {}
        amount = int(tx.get("value", 0)) / (10 ** int(info.get("decimals", 0) or 0))
        outgoing = tx.get("from") == address
        rows.append(f"**{i}.** {'📤 Out' if outgoing else '📥 In'} `{amount:,.4f}` {info.get('symbol', '?')} · {when(tx.get('block_timestamp'))}"
                    f"\n    {short(tx.get('to') if outgoing else tx.get('from'))} · `{str(tx.get('transaction_id', ''))[:16]}…`")
    await event.edit(strings["tokens"].format(LIMIT, address, "\n".join(rows) or strings["notx"]))


@client.Command(command=r"TonWallet (\S+)")
async def tonwallet(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    address = event.pattern_match.group(1).strip()
    if not re.fullmatch(r"[A-Za-z0-9_\-+/=]{48}|-?\d:[0-9a-fA-F]{64}", address):
        return await event.edit(strings["badaddr"].format("TON Address"))
    try:
        info = await client.functions.request(f"{TON_API}/getAddressInformation?address={address}", re_json=True)
        txs = await client.functions.request(f"{TON_API}/getTransactions?address={address}&limit={LIMIT}", re_json=True)
    except Exception as exc:
        return await event.edit(strings["error"].format(type(exc).__name__))
    if not info.get("ok"):
        return await event.edit(strings["error"].format(str(info.get("error", "Bad Address"))[:100]))
    result = info["result"]
    balance = int(result.get("balance", 0)) / 1_000_000_000
    rows = []
    for i, tx in enumerate((txs.get("result") or [])[:LIMIT], 1):
        incoming = tx.get("in_msg") or {}
        outgoing = (tx.get("out_msgs") or [{}])[0] if tx.get("out_msgs") else {}
        if incoming.get("source"):
            direction, amount, peer = "📥 In", int(incoming.get("value", 0)), incoming.get("source")
        elif outgoing:
            direction, amount, peer = "📤 Out", sum(int(m.get("value", 0)) for m in tx["out_msgs"]), outgoing.get("destination")
        else:
            direction, amount, peer = "⚙️ Call", 0, "-"
        fee = int(tx.get("fee", 0)) / 1_000_000_000
        rows.append(f"**{i}.** {direction} `{amount / 1_000_000_000:,.4f}` TON · {when((tx.get('utime') or 0) * 1000)}"
                    f"\n    {short(peer)} · Fee `{fee:.4f}` · `{str(tx.get('transaction_id', {}).get('hash', ''))[:12]}…`")
    await event.edit(strings["ton"].format(address, f"{balance:,.4f}", result.get("state", "?"), LIMIT, "\n".join(rows) or strings["notx"]))


@client.Command(command=r"CTron (\S+)")
async def checktrontransaction(event):
    await event.edit(client.STRINGS["wait"])
    txid = event.pattern_match.group(1).strip()
    if len(txid) != 64 or any(char not in "0123456789abcdefABCDEF" for char in txid):
        return await event.edit(client.getstrings(STRINGS)["badaddr"].format("Transaction Hash"))
    try:
        tx = await client.functions.request(f"{TRON_NODE}/gettransactionbyid", post=True, json={"value": txid}, re_json=True)
        info = await client.functions.request(f"{TRON_NODE}/gettransactioninfobyid", post=True, json={"value": txid}, re_json=True)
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
