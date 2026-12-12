from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Bank Card"
__INFO__ = {"Help": "Store a card in the account database and reveal it only on request.", "Help_fa": "ذخیره کارت بانکی در دیتابیس حساب و نمایش کنترل‌شده اطلاعات.", "Commands": {"{CMD}SetCard '<Number>' <Name>": {"Help": "Save a 16-digit card number and cardholder name.", "Help_fa": "ذخیره شماره ۱۶ رقمی کارت و نام صاحب کارت."}, "{CMD}Card": {"Help": "Show a masked card number.", "Help_fa": "نمایش شماره کارت مخفی."}, "{CMD}CardFull": {"Help": "Reveal the full saved card number.", "Help_fa": "نمایش کامل شماره کارت."}, "{CMD}DelCard": {"Help": "Delete saved card data.", "Help_fa": "حذف اطلاعات کارت."}}}
client.HELP.update({__NAME__: __INFO__})

def _fa(event):
    return get_language("self", account_db=event.client.DB, global_db=client.DB) == "fa"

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
    if not name or len(name) > 80: return await event.edit("نام صاحب کارت معتبر نیست." if _fa(event) else "Invalid cardholder name.")
    if not _luhn(number): return await event.edit("شماره کارت از نظر رقم کنترلی معتبر نیست." if _fa(event) else "The card number failed its checksum.")
    event.client.DB.set_key("BANK_CARD", {"NUMBER": number, "NAME": name})
    await event.edit(("✅ کارت ذخیره شد.\nشماره: " if _fa(event) else "✅ Card saved.\nNumber: ") + "**** **** **** " + number[-4:] + ("\nنام: " if _fa(event) else "\nName: ") + name)

@client.Command(command="Card")
async def get_card(event):
    card = event.client.DB.get_key("BANK_CARD") or {}
    if not card: return await event.edit("کارتی ذخیره نشده است." if _fa(event) else "No card is saved.")
    text = ("💳 **کارت ذخیره‌شده**\n\nشماره: " if _fa(event) else "💳 **SAVED CARD**\n\nNumber: ") + "**** **** **** " + str(card.get("NUMBER", ""))[-4:] + ("\nنام: " if _fa(event) else "\nName: ") + str(card.get("NAME", ""))
    await event.edit(text)

@client.Command(command="CardFull")
async def get_card_full(event):
    card = event.client.DB.get_key("BANK_CARD") or {}
    if not card: return await event.edit("کارتی ذخیره نشده است." if _fa(event) else "No card is saved.")
    await event.edit(("⚠️ **شماره کامل کارت**\n\n" if _fa(event) else "⚠️ **FULL CARD NUMBER**\n\n") + str(card.get("NUMBER", "")) + "\n" + str(card.get("NAME", "")))

@client.Command(command="DelCard")
async def del_card(event):
    event.client.DB.del_key("BANK_CARD")
    await event.edit("🗑 اطلاعات کارت حذف شد." if _fa(event) else "🗑 Saved card data deleted.")
