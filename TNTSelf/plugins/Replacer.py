from TNTSelf import client

__NAME__ = "Replace"
__INFO__ = {
    "Help": "To Replace Words In Text!",
    "Commands": {
        "{CMD}SReplace <FWord>,<TWord>": {
            "Help": "To Replace Words",
            "Input": {
                "<FWord>": "Word For Search",
                "<TWord>": "Word For Replace"
            },
            "Reply": [
                "Text"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

@client.Command(command="SReplace (.*)\\,(.*)")
async def replacer(event):
    await event.edit(client.STRINGS["wait"])
    reply = event.reply_message
    if not reply or not (reply.text or reply.caption):
        return await event.edit(client.STRINGS["replytext"])
    fword = str(event.pattern_match.group(1))
    tword = str(event.pattern_match.group(2))
    lasttext = reply.text or reply.caption
    newtext = lasttext.replace(fword, tword)
    if newtext != lasttext:
        await event.client.send_copy(event.chat_id, reply, text=newtext, reply_to=reply.id)
    await event.delete()