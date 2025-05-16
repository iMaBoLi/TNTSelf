from TNTSelf import client
import secrets
import os

__INFO__ = {
    "Category": "Funs",
    "Name": "Fake Contact",
    "Info": {
        "Help": "To Create Fake Contacts With Pattern Numbers!",
        "Commands": {
            "{CMD}FContact <Count>:<Phone>": {
                "Help": "To Create Fake Contact",
                "Input": {
                    "<Count>": "Count Of Contact",
                    "<Phone>": "Number Of Pattern Contact",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "created": "**{STR} The Fake Contacts With Pattern Phone** ( `{}` ) **Has Been Created!**\n**{STR} Count:** ( `{}` )",
}

@client.Command(command=r"FContact (\d*)\:(\+\d{10,15})")
async def fakecontact(event):
    await event.edit(client.STRINGS["wait"])
    count = int(event.pattern_match.group(1))
    patphone = str(event.pattern_match.group(2))
    count = min(max(count, 5), 5000)
    condata = ""
    for i in range(count):
        intphone = int(patphone.replace("+", ""))
        newphone = "+" + str(intphone + i)
        newname = f"~ Unknown ( {i} )"
        condata += f"""BEGIN:VCARD
FN:{newname}
TEL;CELL;PREF:{newphone}
END:VCARD
"""
    token = secrets.token_hex(nbytes=5)
    confile = event.client.PATH + f"FAKE-{token}-{count}.vcf"
    open(confile, "w").write(condata)
    caption = client.getstrings(STRINGS)["created"].format(patphone, count)
    await event.client.send_file(event.chat_id, confile, caption=caption)
    await event.delete()
    os.remove(confile)