from TNTSelf import client

__INFO__ = {
    "Category": "Practical",
    "Name": "Edit Modes",
    "Info": {
        "Help": "To Setting Edit Modes For Your Texts!",
        "Commands": {
            "{CMD}E<Mode> <On-Off>": {
                "Help": f"To Turn On-Off Edit Modes",
                "Input": {
                    "<Mode>": "Edit Mode",
                },
                "Vars": client.functions.EDITS,
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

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
    if editmode == "Bold":
        await event.edit("**" + event.raw_text + "**")
    elif editmode == "Mono":
        await event.edit("`" + event.raw_text + "`")
    elif editmode == "Italic":
        await event.edit("__" + event.raw_text + "__")
    elif editmode == "Underline":
        await event.edit("//" + event.raw_text + "//")
    elif editmode == "Strike":
        await event.edit("~~" + event.raw_text + "~~")
    elif editmode == "Spoiler":
        await event.edit("||" + event.raw_text + "||")
    elif editmode == "Pre":
        await event.edit("```" + event.raw_text + "```")
    elif editmode == "Quote":
        await event.edit("%%" + event.raw_text + "%%")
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