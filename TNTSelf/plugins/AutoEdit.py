from TNTSelf import client
from .Variebels import add_items

__INFO__ = {
    "Category": "Practical",
    "Name": "Auto Edit",
    "Info": {
        "Help": "To Edit And Add Variebels To Messages!",
        "Commands": {
            "{CMD}AutoEdit <On-Off>": {
                "Help": "To Turn On-Off Auto Edit"
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "change": "**{STR} The Auto Edit Mode Has Been {}!**",
}

@client.Command(command="AutoEdit (On|Off)")
async def setautoedit(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    event.client.DB.set_key("AUTOEDIT_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))

@client.Command(allowedits=False, checkCmd=True)
async def autoedit(event):
    if not event.text: return
    autoed = event.client.DB.get_key("AUTOEDIT_MODE") or "OFF"
    if autoed == "ON":
        tfont = event.client.DB.get_key("TIME_FONT") or 1
        newtext = add_items(getmsg.text, time=True, font=tfont, user=event.sender, chat=event.chat)
        if newtext != event.text:
            await event.edit(newtext)