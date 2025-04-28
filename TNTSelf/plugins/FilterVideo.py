from TNTSelf import client
import os
import secrets

__INFO__ = {
    "Category": "Convert",
    "Name": "Filter Video",
    "Info": {
        "Help": "To Convert Video And Add Filters To Video!",
        "Commands": {
            "{CMD}SVBw": {
                "Help": "To Get Black White Video",
                "Reply": ["Video"],
            },
            "{CMD}SVNegative": {
                "Help": "To Get Negative Video",
                "Reply": ["Video"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "coning": "**{STR} Adding** ( `{}` ) **Filter To Video ...**",
    "caption": "**{STR} The Filter** ( `{}` ) **iS Added To Video!**"
}

@client.Command(command="SV(Bw|Negative)")
async def editvideo(event):
    await event.edit(client.STRINGS["wait"])
    vfilter = event.pattern_match.group(1).title()
    if reply:= event.checkReply(["Video"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    token = secrets.token_hex(nbytes=5)
    filename = event.client.PATH + f"VF-{token}-{vfilter}.mp4"
    callback = event.progress(download=True)
    file = await event.reply_message.download_media(filename, progress_callback=callback)
    addfilter = "BlackWhite" if vfilter == "Bw" else "Negative"
    await event.edit(client.getstrings(STRINGS)["coning"].format(addfilter))
    outfile = event.client.PATH + f"FilterVideo-{token}-{str(vfilter)}.mp4"
    if vfilter == "Bw":
        cmd = f'ffmpeg -i "{file}" -vf format=gray {outfile} -y'
    elif vfilter == "Negative":
        cmd = f'ffmpeg -i "{file}" -vf lutyuv="y=negval:u=negval:v=negval" {outfile} -y'
    await client.functions.runcmd(cmd)
    callback = event.progress(upload=True)
    caption = client.getstrings(STRINGS)["caption"].format(addfilter)
    upfile = await event.client.upload_file(outfile, progress_callback=callback)
    await event.client.send_file(event.chat_id, upfile, caption=caption, supports_streaming=True)
    os.remove(file)
    os.remove(outfile)
    await event.delete()
