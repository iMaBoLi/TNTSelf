from TNTSelf import client
from telethon import functions, types, Button
from urllib.parse import quote
import requests
import secrets
import os

__INFO__ = {
    "Category": "Usage",
    "Name": "Aparat",
    "Info": {
        "Help": "To Download And Search On Aparat!",
        "Commands": {
            "{CMD}SetYTCookie":  {
                "Help": "To Set Aparat Cookie File",
                "Reply": ["TXT File"],
            },
            "{CMD}SAparat <Text>": {
                "Help": "To Search On Aparat",
                "Input": {
                    "<Text>": "Query For Search",
                },
            },
            "{CMD}DAparat <Link>": {
                "Help": "To Download Video Or Audio",
                "Input": {
                    "<Link>": "Link Of Aparat",
                },
            },
            "{CMD}GAparat <Link>": {
                "Help": "To Get Video Info",
                "Input": {
                    "<Link>": "Link Of Aparat",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "invalidid": "**{STR} The Entered Aparat VideoID** ( `{}` ) **Is Invalid!**",
    "downvideo": "**{STR} Downloadig Video From Aparat ...**\n\n**{STR} VideoID:** ( `{}` )\n**{STR} Quality:** ( `{}` )",
    "downaudio": "**{STR} Downloadig Audio From Aparat ...**\n\n**{STR} VideoID:** ( `{}` )",
    "videoinfo": "**{STR} Title:** ( `{}` )\n\n**{STR} VideoID:** ( `{}` )\n**{STR} Views:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n**{STR} Uploader:** ( `{}` )\n\n**{STR} Link:** ( {} )",
    "description": "**{STR} Video Description:** ( `{}` )",
    "notsearch": "**{STR} The Aparat Results For Query** ( `{}` ) **Is Not Founded!**",
    "searchinfo": "**{STR} Link:** ( {} )\n\n**{STR} Title:** ( `{}` )\n**{STR} VideoID:** ( `{}` )\n**{STR} Uploader:** ( `{}` )\n**{STR} Views:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n\n**[{STR} Get Full Info]({})  -  [{STR} Downlaod]({})**",
    "downcompleted": "**{STR} The Download From Aparat Completed!**",
    "searchs": "**__{STR} The Aparat Contents Search For Query**__ ( `{}` ) **__Is Sended!**__",
}

def aparat_info(videoid):
    headers = {
        "User-Agent": client.UAGS()
    }
    url = f"https://www.aparat.com/etc/api/video/videohash/{videoid}"
    result = requests.get(url, headers=headers)
    if result.status_code != 200:
        return None
    result = result.json()
    videos = result.get("video", {})
    return videos

def aparat_search(query):
    headers = {
        "User-Agent": client.UAGS()
    }
    nquery = quote(query, safe="")
    url = f"https://www.aparat.com/etc/api/videoBySearch/text/{nquery}/perpage/20"
    result = requests.get(url, headers=headers)
    result = result.json()
    videos = result.get("videobysearch", [])
    return videos
    
@client.Command(command=r"DAparat (?:https?:\/\/)?(?:www\.)?aparat\.com\/(?:v\/|video\/)([\w-]+)")
async def aparatdownloader(event):
    await event.edit(client.STRINGS["wait"])
    videoid = event.pattern_match.group(1)
    info = aparat_info(videoid)
    if not info:
        return await event.edit(client.getstrings(STRINGS)["invalidid"].format(videoid))
    videoid = info["uid"]
    res = await event.client.inline_query(client.bot.me.username, f"GetAparat:{event.chat_id}:{videoid}")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern=r"GetAparat\:(.*)\:(.*)")
async def inpineaparat(event):
    chatid = event.pattern_match.group(1)
    videoid = event.pattern_match.group(2)
    info = aparat_info(videoid)
    videoid = info["uid"]
    link = f"https://www.aparat.com/v/{videoid}"
    title = info["title"]
    viewcount = str("{:,}".format(info["visit_cnt"])) + " Views"
    likecount = str("{:,}".format(info["like_cnt"]))
    text = client.getstrings(STRINGS)["videoinfo"].format(title, videoid, viewcount, likecount, client.functions.convert_time(info["duration"]), info["sender_name"], link)
    thumb = event.client.user.PATH + f"Aparatthumb-{videoid}.jpg"
    await client.functions.download_file(info["big_poster"], thumb)
    buttons = []
    if info["file_link"]:
        filesize = client.functions.get_file_size(info["file_link"])
        filesize = client.functions.convert_bytes(filesize)
        buttons.append(Button.inline(f"• 240p ( {filesize} ) •", data=f"DownAparat:{chatid}:{videoid}:Video:240p"))
    for video in info["file_link_all"]:
        quality = video["profile"]
        if quality:
            filesize = client.functions.get_file_size(video["url"])
            filesize = client.functions.convert_bytes(filesize)
            buttons.append(Button.inline(f"• {quality} ( {filesize} ) •", data=f"DownAparat:{chatid}:{videoid}:Video:{quality}"))
    if buttons:
        buttons = list(client.functions.chunks(buttons, 2))
        buttons.append([Button.inline(f"• Audio •", data=f"DownAparat:{chatid}:{videoid}:Audio:000p")])
    else:
        buttons.append([Button.inline(f"• Nothing •", data="Empty")])
    await event.answer(
        [
            event.builder.photo(
                thumb,
                text=text,
                buttons=buttons,
            )
        ],
    )

@client.Callback(data=r"DownAparat\:(.*)\:(.*)\:(.*)\:(.*)")
async def downaparat(event):
    chatid = int(event.data_match.group(1).decode('utf-8'))
    videoid = event.data_match.group(2).decode('utf-8')
    downtype = event.data_match.group(3).decode('utf-8')
    quality = event.data_match.group(4).decode('utf-8')
    intquality = int(quality.replace("p", ""))
    info = aparat_info(videoid)
    videoid = info["uid"]
    link = f"https://www.aparat.com/v/{videoid}"
    title = info["title"]
    viewcount = str("{:,}".format(info["visit_cnt"])) + " Views"
    likecount = str("{:,}".format(info["like_cnt"]))
    caption = client.getstrings(STRINGS)["videoinfo"].format(title, videoid, viewcount, likecount, client.functions.convert_time(info["duration"]), info["sender_name"], link)
    if downtype == "Video":
        await event.edit(client.getstrings(STRINGS)["downvideo"].format(videoid, quality), file=None)
        ext = ".mp4"
        filename = info["title"] + ext
        attributes = [types.DocumentAttributeVideo(duration=info["duration"], w=intquality, h=intquality, supports_streaming=True), types.DocumentAttributeFilename(file_name=filename)]
    elif downtype == "Audio":
        await event.edit(client.getstrings(STRINGS)["downaudio"].format(videoid))
        ext = ".mp3"
        filename = info["title"] + ext
        attributes = [types.DocumentAttributeAudio(duration=info["duration"], voice=False, title=info["title"], performer=info["sender_name"]), types.DocumentAttributeFilename(file_name=filename)]
    token = secrets.token_hex(nbytes=5)
    thumb = event.client.user.PATH + f"APTHUMB-{token}-{videoid}.jpg"
    if not os.path.exists(thumb):
        await client.functions.download_file(info["big_poster"], thumb)
    vidurl = ""
    for video in info["file_link_all"]:
        if str(quality) == video["profile"]:
            vidurl = video["urls"][0]
    if not vidurl and str(quality) in ["240p", "000p"]:
        vidurl = info["file_link"]
    filename = event.client.user.PATH + f'Aparat-{downtype}-{videoid}{quality}{ext}'
    await client.functions.download_file(vidurl, filename, event=event)
    callback = client.progress(event, upload=True)
    uploadfile = await event.client.user.fast.upload(filename, progress_callback=callback)
    await event.client.user.send_file(chatid, uploadfile, thumb=thumb, attributes=attributes, caption=caption)
    os.remove(filename)
    os.remove(thumb)
    await event.edit(text=client.getstrings(STRINGS)["downcompleted"])

@client.Command(command=r"GAparat (?:https?:\/\/)?(?:www\.)?aparat\.com\/(?:v\/|video\/)([\w-]+)")
async def aparatinfo(event):
    await event.edit(client.STRINGS["wait"])
    videoid = event.pattern_match.group(1)
    info = aparat_info(videoid)
    if not info:
        return await event.edit(client.getstrings(STRINGS)["invalidid"].format(videoid))
    videoid = info["uid"]
    link = f"https://www.aparat.com/v/{videoid}"
    title = info["title"]
    viewcount = str("{:,}".format(info["visit_cnt"])) + " Views"
    likecount = str("{:,}".format(info["like_cnt"]))
    caption = client.getstrings(STRINGS)["videoinfo"].format(title, videoid, viewcount, likecount, client.functions.convert_time(info["duration"]), info["sender_name"], link)
    token = secrets.token_hex(nbytes=5)
    thumb = event.client.PATH + f"APTHUMB-{token}-{videoid}.jpg"
    await client.functions.download_file(info["big_poster"], thumb)
    send = await event.client.send_file(event.chat_id, thumb, caption=caption)
    if info["description"]:
        description = str(info["description"])[:3000]
        desctext = client.getstrings(STRINGS)["description"].format(description)
        await send.reply(desctext)
    await event.delete()

@client.Command(command=r"SAparat (.*)")
async def aparatsearch(event):
    await event.edit(client.STRINGS["wait"])
    
    query = event.pattern_match.group(1)
    
    results = aparat_search(query)
    
    if not results:
        return await event.edit(client.getstrings(STRINGS)["notsearch"].format(query))
        
    medias = []
    for result in results:
        videoid = result["uid"]
        link = f"https://www.aparat.com/v/{videoid}"
        viewcount = str("{:,}".format(info["visit_cnt"])) + " Views"
        infoshare = f"http://t.me/share/text?text={client.CMD}GAparat+{link}"
        downshare = f"http://t.me/share/text?text={client.CMD}DAparat+{link}"
        caption = client.getstrings(STRINGS)["searchinfo"].format(link, result["title"], videoid, result["username"], viewcount, client.functions.convert_time(result["duration"]), infoshare, downshare)
        
        token = secrets.token_hex(nbytes=5)

        thumb = event.client.PATH + f'APTHUMB-{token}-{videoid}.jpg'
        thumburl = result["big_poster"]
        await client.functions.download_file(thumburl, thumb)
        
        medias.append({"image": thumb, "caption": caption})
        
        if len(medias) >= 10:
            break
        
    if medias:
        photos = [img["image"] for img in medias]
        messages = await event.client.send_file(event.chat_id, photos)
        for i, msg in enumerate(messages):
            caption = medias[i]["caption"]
            await msg.edit(caption)
            os.remove(medias[i]["image"])
        await messages[0].reply(client.getstrings(STRINGS)["searchs"].format(query))
        await event.delete()
    else:
        text = client.getstrings(STRINGS)["notsearch"].format(query)
        await event.edit(text)