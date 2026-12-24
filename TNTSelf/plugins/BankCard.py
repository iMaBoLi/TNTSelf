from TNTSelf import client
from TNTSelf.functions.strings import themed

__NAME__ = "Bank Card"
__INFO__ = {"Help": "Store A Card In The Account Database And Reveal It Only On Request.", "Commands": {"{CMD}SetCard '<Number>' <Name>": {"Help": "Save A 16-digit Card Number And Cardholder Name."}, "{CMD}Card": {"Help": "Show A Masked Card Number."}, "{CMD}CardFull": {"Help": "Reveal The Full Saved Card Number."}, "{CMD}DelCard": {"Help": "Delete Saved Card Data."}}}
client.HELP.update({__NAME__: __INFO__})


def _luhn(number):
    digits = [int(x) for x in number]
    total = 0
    parity = len(digits) % 2
    for i, digit in enumerate(digits):
        if i % 2 == parity:
            digit *= 2
            if digit > 9: digit -= 9
        total += digit
    return total % 10 == 0

@client.Command(command=r"SetCard\s+'(\d{16})'\s+(.+)")
async def set_card(event):
    number, name = event.pattern_match.group(1), event.pattern_match.group(2).strip()
    if not name or len(name) > 80: return await event.edit("**֍ Invalid Cardholder Name.**")
    if not _luhn(number): return await event.edit("**֍ The Card Number Failed Its Checksum.**")
    event.client.DB.set_key("BANK_CARD", {"NUMBER": number, "NAME": name})
    await event.edit(themed(("✅ Card Saved.\nNumber: ") + "**** **** **** " + number[-4:] + ("\nName: ") + name))

@client.Command(command="Card")
async def get_card(event):
    card = event.client.DB.get_key("BANK_CARD") or {}
    if not card: return await event.edit("**֍ No Card Is Saved.**")
    text = ("💳 **SAVED CARD**\n\nNumber: ") + "**** **** **** " + str(card.get("NUMBER", ""))[-4:] + ("\nName: ") + str(card.get("NAME", ""))
    await event.edit(text)

@client.Command(command="CardFull")
async def get_card_full(event):
    card = event.client.DB.get_key("BANK_CARD") or {}
    if not card: return await event.edit("**֍ No Card Is Saved.**")
    await event.edit(("⚠️ **FULL CARD NUMBER**\n\n") + str(card.get("NUMBER", "")) + "\n" + str(card.get("NAME", "")))

@client.Command(command="DelCard")
async def del_card(event):
    event.client.DB.del_key("BANK_CARD")
    await event.edit("**֍ 🗑 Saved Card Data Deleted.**")
