from TNTSelf import client
import string
import random

__INFO__ = {
    "Category": "Funs",
    "Name": "Password",
    "Info": {
        "Help": "To Generate Random Passwords!",
        "Commands": {
            "{CMD}GenPass <Count>": {
                "Help": "To Generate Password",
                "Input": {
                    "<Count>": "Number Of Password",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "pass": """
**{STR} Passwords:**:\n
**    - Very Easy:** ( `{}` )
**    - Easy:** ( `{}` )
**    - Medium:** ( `{}` )
**    - Hard:** ( `{}` )
""",
}

@client.Command(command="GenPass (\\d*)")
async def password(event):
    await event.edit(client.STRINGS["wait"])
    count = int(event.pattern_match.group(1))
    count = count if count < 20 else 20
    veasy = string.ascii_letters
    easy = string.ascii_letters + string.digits
    medium = string.ascii_letters + string.digits + "@#$"
    hard = string.ascii_letters + string.digits + ".,*:;!?@#$_&-+()/~|÷×={}[]%"
    veasypass = ""
    easypass = ""
    mediumpass = ""
    hardpass = ""
    for i in range(count):
        veasychr = veasy.replace("`", "").replace(" ", "")
        veasypass += random.choice(veasychr)
        easychr = easy.replace("`", "").replace(" ", "")
        easypass += random.choice(easychr)
        mediumchr = medium.replace("`", "").replace(" ", "")
        mediumpass += random.choice(mediumchr)
        hardchr = hard.replace("`", "").replace(" ", "")
        hardpass += random.choice(hardchr)
    text = client.getstrings(STRINGS)["pass"].format(veasypass, easypass, mediumpass, hardpass)
    await event.edit(text)