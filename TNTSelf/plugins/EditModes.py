from TNTSelf import client
import random

__NAME__ = "Edit Modes"
__INFO__ = {
    "Help": "To Setting Edit Modes For Your Texts!",
    "Commands": {
        "{CMD}E<Mode> <On-Off>": {
            "Input": {
                "<Mode>": "Edit Mode"
            },
            "Vars": client.functions.EDITS
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "editmode": "**{STR} The Edit Mode** ( `{}` ) **Has Been {}!**"
}

PATTERN = ""
for Mode in client.functions.EDITS:
    PATTERN += Mode + "|"
PATTERN = PATTERN[:-1]

@client.Command(command=f"E({PATTERN}) (On|Off)")
async def editmodechanger(event):
    await event.edit(client.STRINGS["wait"])
    editmode = event.pattern_match.group(1).title()
    change = event.pattern_match.group(2).upper()
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    getMode = event.client.DB.get_key("EDIT_MODE")
    if change == "ON":
        event.client.DB.set_key("EDIT_MODE", editmode)
    else:
        if getMode == editmode:
            event.client.DB.set_key("EDIT_MODE", None)
    text = client.getstrings(STRINGS)["editmode"].format(editmode, showchange)
    await event.edit(text)

@client.Command(allowedits=False, checkCmd=True)
async def editmodes(event):
    if not event.raw_text: return
    editmode = event.client.DB.get_key("EDIT_MODE") or ""
    if editmode == "Random":
        editmode = random.choice(list(client.functions.EDITS.keys()))
    if editmode in ["Bold", "Mono", "Italic", "Underline", "Strike", "Spoiler", "Pre", "Quote"]:
        emode = client.functions.EDITS[editmode]
        if editmode == "Quote":
            await event.edit("\n".join(f"> {line}" for line in event.raw_text.split("\n")))
        else:
            await event.edit(emode + event.raw_text + emode)
    elif editmode == "Hashtag":
        newtext = event.raw_text.replace(" ", "_")
        newtext = newtext.replace("\n", "_")
        await event.edit("#" + newtext)
    elif editmode == "Mention":
        if event.is_reply:
            userid = event.reply_message.sender_id
        elif event.is_private:
            userid = event.chat_id
        else:
            userid = event.sender_id
        text = f"[{event.raw_text}](tg://user?id={userid})"
        await event.edit(text)
    elif editmode == "Mix":
        newtext = ""
        for word in event.raw_text.split(" "):
            emode = random.choice(["Bold", "Mono", "Italic", "Underline", "Strike", "Spoiler"])
            emode = client.functions.EDITS[emode]
            newtext += f"{emode}{word}{emode} "
        await event.edit(newtext)
    