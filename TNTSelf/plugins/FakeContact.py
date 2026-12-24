import os
import secrets
from TNTSelf import client

__NAME__ = "Fake Contact"
__INFO__ = {"Help": "Generate A Standards-compliant VCF Contact File From A Phone-number Sequence.", "Commands": {"{CMD}FContact <Count>:<Phone>": {"Help": "Create Up To 500 Contacts, e.g. FContact 50:+989120000000."}}}
client.HELP.update({__NAME__: __INFO__})

def _escape(value):
    return str(value).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

@client.Command(command=r"FContact\s+(\d{1,4}):\+(\d{7,14})")
async def fake_contact(event):
    count = min(max(int(event.pattern_match.group(1)), 1), 500)
    prefix = event.pattern_match.group(2)
    if len(str(int(prefix) + count - 1)) > 15:
        return await event.edit("**֍ Phone Range Exceeds The International Length Limit.**")
    path = event.client.PATH + "contacts-" + secrets.token_hex(5) + ".vcf"
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as output:
            for index in range(count):
                phone = "+" + str(int(prefix) + index)
                name = "TNT Contact " + str(index + 1)
                output.write("BEGIN:VCARD\nVERSION:3.0\nFN:" + _escape(name) + "\nTEL;TYPE=CELL:" + phone + "\nEND:VCARD\n")
        await event.client.send_file(event.chat_id, path, caption=(f"**֍ ✅ Created {count} Contacts.**"), force_document=True)
        await event.delete()
    finally:
        if os.path.isfile(path): os.remove(path)
