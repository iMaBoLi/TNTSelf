import os
import secrets
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Fake Contact"
__INFO__ = {"Help": "Generate a standards-compliant VCF contact file from a phone-number sequence.", "Help_fa": "ساخت فایل مخاطبین VCF از یک بازه شماره تلفن.", "Commands": {"{CMD}FContact <Count>:<Phone>": {"Help": "Create up to 500 contacts, e.g. FContact 50:+989120000000.", "Help_fa": "ساخت حداکثر ۵۰۰ مخاطب؛ نمونه: FContact 50:+989120000000."}}}
client.HELP.update({__NAME__: __INFO__})

def _escape(value):
    return str(value).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

@client.Command(command=r"FContact\s+(\d{1,4}):\+(\d{7,14})")
async def fake_contact(event):
    count = min(max(int(event.pattern_match.group(1)), 1), 500)
    prefix = event.pattern_match.group(2)
    if len(str(int(prefix) + count - 1)) > 15:
        return await event.edit("محدوده شماره نامعتبر است." if get_language("self", account_db=event.client.DB, global_db=client.DB) == "fa" else "Phone range exceeds the international length limit.")
    path = event.client.PATH + "contacts-" + secrets.token_hex(5) + ".vcf"
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as output:
            for index in range(count):
                phone = "+" + str(int(prefix) + index)
                name = "TNT Contact " + str(index + 1)
                output.write("BEGIN:VCARD\nVERSION:3.0\nFN:" + _escape(name) + "\nTEL;TYPE=CELL:" + phone + "\nEND:VCARD\n")
        fa = get_language("self", account_db=event.client.DB, global_db=client.DB) == "fa"
        await event.client.send_file(event.chat_id, path, caption=(f"✅ {count} مخاطب ساخته شد." if fa else f"✅ Created {count} contacts."), force_document=True)
        await event.delete()
    finally:
        if os.path.isfile(path): os.remove(path)
