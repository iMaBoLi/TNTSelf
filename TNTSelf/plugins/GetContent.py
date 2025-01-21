from TNTSelf import client
import os

__INFO__ = {
    "Category": "Practical",
    "Name": "Get Content",
    "Info": {
        "Help": "To Get Content With Telegram Link!",
        "Commands": {
            "{CMD}GetContent <Link>": {
                "Help": "To Get Content",
                "Input": {
                    "<Name>": "Telegram Post Link",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "notcon": "**{STR} The Telegram Content In Link** ( `{}` ) **Is Not Founded!**",
}

@client.Command(command="GetContent (.*)")
async def getcontent(event):
    await event.edit(client.STRINGS["wait"])
    link = event.pattern_match.group(1)
    chatid = str(link.split("/")[-2])
    msgid = link.split("/")[-1]
    if chatid.isdigit():
        if "-100" not in chatid:
            chatid = f"-100{chatid}"
        chatid = int(chatid)
    try:
        getmsg = await event.client.get_messages(chatid, ids=int(msgid))
    except:
        return await event.edit(client.getstrings(STRINGS)["notcon"].format(link))
    if not getmsg:
        return await event.edit(client.getstrings(STRINGS)["notcon"].format(link))
    try:
        await event.respond(getmsg)
        await event.delete()
    except:
        if getmsg.media:
            if getmsg.file.size > client.MAX_SIZE:
                return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
            callback = event.progress(download=True)
            file = await getmsg.download_media(event.client.PATH, progress_callback=callback)
            attributes = None
            if hasattr(getmsg.media, "document") and hasattr(getmsg.media.document, "attributes"):
                attributes = attributes
            callback = event.progress(upload=True)
            upfile = await event.client.fast.upload(file, progress_callback=callback)
            await event.client.send_file(event.chat_id, upfile, caption=getmsg.text, attributes=attributes)
            os.remove(file)
        else:
            await event.respond(getmsg.text)
        await event.delete()