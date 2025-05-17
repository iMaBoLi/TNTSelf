from TNTSelf import client
from telethon import types, Button
from PIL import Image
import os
import secrets
import subprocess
import json

__INFO__ = {
    "Category": "Tools",
    "Name": "Logo",
    "Info": {
        "Help": "To Setting And Adding Custom Logo To Images or Videos!",
        "Commands": {
            "{CMD}SetLogo": {
                "Help": "To Set Logo",
                "Reply": ["Photo"]
            },
            "{CMD}GetLogo": {
                "Help": "To Get Logo",
            },
            "{CMD}AddLogo": {
                "Help": "To Add Logo To Image or Video",
                "Reply": ["Photo", "Video"]
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "save": "**{STR} The Logo Image Has Been Saved!**",
    "notsave": "**{STR} The Logo Image Is Not Saved!**",
    "getlogo": "**{STR} The Logo Image!**",
    "sizelogo": "**{STR} Select Size Of Logo For Adding To {}:**",
    "wherelogo": "**{STR} Select Location Of Logo For Adding To {}:**",
    "adding": "**{STR} The Logo Is Adding To Your {}!**\n\n`{STR} Please Wait ...`",
    "added": "**{STR} The Logo Is Added To Your {} Successfully!**"
}

@client.Command(command="SetLogo")
async def setlogo(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    info = await event.reply_message.save()
    event.client.DB.set_key("LOGO_FILE", info)
    LOGO = event.client.PATH + "LOGO.png"
    await event.client.download_media(event.reply_message, LOGO)
    await event.edit(client.getstrings(STRINGS)["save"])
    
@client.Command(command="GetLogo")
async def getlogo(event):
    await event.edit(client.STRINGS["wait"])
    LOGO = event.client.PATH + "LOGO.png"
    if not os.path.exists(LOGO):
        info = event.client.DB.get_key("LOGO_FILE") or {}
        if not info:
            return await event.edit(client.getstrings(STRINGS)["notsave"])
        get = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
        await get.download_media(LOGO)
    caption = client.getstrings(STRINGS)["getlogo"]
    await event.client.send_file(event.chat_id, LOGO, force_document=True, caption=caption)
    await event.delete()
    
@client.Command(command="AddLogo")
async def addlogo(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo", "Video"]):
        return await event.edit(reply)
    if event.reply_message.file.size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    LOGO = event.client.PATH + "LOGO.png"
    if not os.path.exists(LOGO):
        info = event.client.DB.get_key("LOGO_FILE") or {}
        if not info:
            return await event.edit(client.getstrings(STRINGS)["notsave"])
        get = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
        await get.download_media(LOGO)
    token = secrets.token_hex(nbytes=5)
    downfile = event.client.PATH + f"LOGOFILE-{token}"
    callback = event.progress(download=True)
    downfile = await event.reply_message.download_media(downfile, progress_callback=callback)
    cover = None
    if event.reply_message.document.thumbs:
        downthumb = event.client.PATH + token
        cover = await event.reply_message.download_media(downthumb, thumb=-1)
    addlogos = event.client.DB.get_key("ADDING_LOGOS") or {}
    addlogos[token] = {"file": downfile, "cover": cover, "chatid": event.chat_id, "type": event.reply_message.mediatype(), "size": None}
    event.client.DB.set_key("ADDING_LOGOS", addlogos)
    res = await event.client.inline_query(client.bot.me.username, f"AddLogo:{token}")
    await res[0].click(event.chat_id, reply_to=event.reply_message.id)
    await event.delete()
    
@client.Inline(pattern=r"AddLogo\:(.*)")
async def addlogo_inline(event):
    token = event.pattern_match.group(1)
    addlogos = event.client.user.DB.get_key("ADDING_LOGOS") or {}
    text = client.getstrings(STRINGS)["sizelogo"].format(addlogos[token]["type"])
    buttons = []
    for size in ["Very Small", "Small", "Medium", "Big", "Very Big"]:
        ssize = size.replace(" ", "").lower()
        buttons.append(Button.inline(f"• {size} •", data=f"WAddLogo:{token}:{ssize}"))
    buttons = client.functions.chunker(buttons, [2, 1, 2])
    await event.answer([event.builder.article("TNTSelf - Add Logo", text=text, buttons=buttons)])

@client.Callback(data=r"WAddLogo\:(.*)\:(.*)")
async def waddlogo(event):
    token = event.data_match.group(1).decode('utf-8')
    size = event.data_match.group(2).decode('utf-8')
    addlogos = event.client.user.DB.get_key("ADDING_LOGOS") or {}
    addlogos[token]["size"] = size
    event.client.user.DB.set_key("ADDING_LOGOS", addlogos)
    text = client.getstrings(STRINGS)["wherelogo"].format(addlogos[token]["type"])
    buttons = []
    for where in ["↖️", "⬆️", "↗️", "⬅️", "⏺", "➡️", "↙️", "⬇️", "↘️"]:
        buttons.append(Button.inline(f"{where}", data=f"FAddLogo:{token}:{where}"))
    buttons = list(client.functions.chunks(buttons, 3))
    await event.edit(text=text, buttons=buttons)
    
@client.Callback(data=r"FAddLogo\:(.*)\:(.*)")
async def faddlogo(event):
    
    token = event.data_match.group(1).decode('utf-8')
    where = event.data_match.group(2).decode('utf-8')
    
    addlogos = event.client.user.DB.get_key("ADDING_LOGOS") or {}
    info = addlogos[token]
    downfile = info["file"]
    cover = info["cover"]
    media_type = info["type"]
    chatid = info["chatid"]
    size = info["size"]
    
    logo = event.client.user.PATH + "LOGO.png"

    await event.edit(client.getstrings(STRINGS)["adding"].format(media_type))
    
    token = secrets.token_hex(nbytes=5)
    output = event.client.user.PATH + f"FinalLogo-{token}.{downfile.split('.')[-1]}"
    
    if "Photo" in media_type:
        image = Image.open(downfile).convert("RGBA")
        width, height = image.size
        logimg = Image.open(logo).convert("RGBA")
        SIZES = {"verysmall": 6, "small": 5, "medium": 4, "big": 3, "verybig": 2}
        numsize = SIZES[size]
        minsize = min(width, height)
        lwidth, lheight = round(minsize / numsize), round(minsize / numsize)
        logimg = logimg.resize((lwidth, lheight))
        WHERES = {
            "↖️": [20, 20],
            "⬆️": [(width - lwidth) / 2, 20],
            "↗️": [(width - lwidth) - 20, 20],
            "⬅️": [20, (height - lheight) / 2],
            "⏺": [(width - lwidth) / 2, (height - lheight) / 2],
            "➡️": [(width - lwidth) - 20, (height - lheight) / 2],
            "↙️": [20, (height - lheight) - 20],
            "⬇️": [(width - lwidth) / 2, (height - lheight) - 20],
            "↘️": [(width - lwidth) - 20, (height - lheight) - 20],
        }
        where_pos = round(WHERES[where][0]), round(WHERES[where][1])
        image.paste(logimg, where_pos, logimg)
        image.save(output)
        
        attributes = []
        force_document = True
        
    else:
        
        SIZES = {"verysmall": 6, "small": 5, "medium": 4, "big": 3, "verybig": 2}
        numsize = SIZES[size]
        
        probe_cmd = f"ffprobe -v error -show_entries stream=width,height,duration -of json {downfile}"
        
        probe = await client.functions.runcmd(probe_cmd)
        video_info = json.loads(probe[0])
        
        duration = video_info["streams"][0]["duration"]
        width = video_info["streams"][0]["width"]
        height = video_info["streams"][0]["height"]
        
        minsize = min(width, height)
        lwidth, lheight = round(minsize / numsize), round(minsize / numsize)
        
        WHERES = {
            "↖️": [20, 20],
            "⬆️": [(width - lwidth) / 2, 20],
            "↗️": [(width - lwidth) - 20, 20],
            "⬅️": [20, (height - lheight) / 2],
            "⏺": [(width - lwidth) / 2, (height - lheight) / 2],
            "➡️": [(width - lwidth) - 20, (height - lheight) / 2],
            "↙️": [20, (height - lheight) - 20],
            "⬇️": [(width - lwidth) / 2, (height - lheight) - 20],
            "↘️": [(width - lwidth) - 20, (height - lheight) - 20],
        }

        x, y = round(WHERES[where][0]), round(WHERES[where][1])
        
        ffmpeg_cmd = f'ffmpeg -i {downfile} -i {logo} -filter_complex "[1:v]scale={lwidth}:-1[logo];[0:v][logo]overlay={x}:{y}" -c:a copy -y {output}'
        await client.functions.runcmd(ffmpeg_cmd)
        
        attributes = [types.DocumentAttributeVideo(duration=round(float(duration)), w=round(int(width)), h=round(int(height)), supports_streaming=True)]
        force_document = False
    
    caption = client.getstrings(STRINGS)["added"].format(media_type)
    
    callback = client.progress(event=event, upload=True)
    await event.client.user.send_file(chatid, output, thumb=cover, attributes=attributes, force_document=force_document, caption=caption, progress_callback=callback)
    
    os.remove(downfile)
    os.remove(output)
    if cover:
        os.remove(cover)

    await event.edit(client.getstrings(STRINGS)["added"].format(media_type))