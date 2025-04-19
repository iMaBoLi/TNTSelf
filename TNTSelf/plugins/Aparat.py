from TNTSelf import client
from telethon import functions, types, Button
from urllib.parse import quote
import requests
import os

__INFO__ = {
    "Category": "Usage",
    "Name": "Aparat",
    "Info": {
        "Help": "To Download And Search On Aparat!",
        "Commands": {
            "{CMD}SetYTCookie":  {
                "Help": "To Set Youtube Cookie File",
                "Reply": ["TXT File"],
            },
            "{CMD}AparatSearch <Text>": {
                "Help": "To Search On Youtube",
                "Input": {
                    "<Text>": "Query For Search",
                },
            },
            "{CMD}AparatVideo <Link>": {
                "Help": "To Download Video",
                "Input": {
                    "<Link>": "Link Of Youtube",
                },
            },
            "{CMD}AparatAudio <Link>": {
                "Help": "To Download Audio",
                "Input": {
                    "<Link>": "Link Of Youtube",
                },
            },
            "{CMD}AparatInfo <Link>": {
                "Help": "To Get Video Info",
                "Input": {
                    "<Link>": "Link Of Youtube",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "invalidid": "**{STR} The Entered Aparat VideoID** ( `{}` ) **Is Invalid!**",
    "downvideo": "**{STR} Downloadig Video From Aparat ...**\n\n**{STR} VideoID:** ( `{}` )\n**{STR} Quality:** ( `{}` )",
    "downaudio": "**{STR} Downloadig Audio From Aparat ...**\n\n**{STR} VideoID:** ( `{}` )\n**{STR} Quality:** ( `{}` )",
    "description": "**{STR} Description:** ( `{}` )",
    "videoinfo": "**{STR} Aparat Link:** ( {} )\n**{STR} Title:** ( `{}` )\n\n**{STR} VideoID:** ( `{}` )\n**{STR} Views:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n\n**{STR} Uploader:** ( `{}` )",
    "notsearch": "**{STR} The Aparat Results For Query** ( `{}` ) **Is Not Founded!**",
    "searchinfo": "**{STR} Aparat Link:** ( {} )\n**{STR} Title:** ( `{}` )\n**{STR} VideoID:** ( `{}` )\n**{STR} Uploader:** ( `{}` )\n**{STR} Views:** ( `{}` )\n**{STR} Duration:** ( `{}` )",
}

def aparat_info(videoid):
    headers = headers = {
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
    headers = headers = {
        "User-Agent": client.UAGS()
    }
    nquery = quote(query)
    url = f"https://www.aparat.com/etc/api/videoBySearch/text/{nquery}/perpage/10"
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
    res = await event.client.inline_query(client.bot.me.username, f"GetAparat:{videoid}")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern=r"GetAparat\:(.*)")
async def inpineaparat(event):
    videoid = event.pattern_match.group(1)
    info = aparat_info(videoid)
    videoid = info["uid"]
    link = f"https://www.aparat.com/v/{videoid}"
    title = info["title"]
    viewcount = str(info["visit_cnt"]) + " Views"
    uploader = f'[{info["sender_name"]}](https://www.aparat.com/{info["username"]})'
    text = client.getstrings(STRINGS)["videoinfo"].format(link, title, videoid, viewcount, info["like_cnt"], client.functions.convert_time(info["duration"]), uploader)
    thumb = types.InputWebDocument(info["big_poster"], 0, "image/jpg", [])
    buttons = []
    for video in info["file_link_all"]:
        quality = video["profile"]
        buttons.append(Button.inline(f"• {quality} •", data=f"DownAparat:{videoid}:Video:{quality}"))
    buttons = list(client.functions.chunks(buttons, 2))
    buttons.append([Button.inline(f"• Audio •", data=f"DownAparat:{videoid}:Audio:0")])
    await event.answer(
        [
            event.builder.article(
            title="TNTSelf - Aparat",
            text=text,
            buttons=buttons,
            thumb=thumb,
            )
        ],
    )

@client.Callback(data=r"DownAparat\:(.*)\:(.*)\:(.*)")
async def downaparat(event):
    videoid = event.data_match.group(1).decode('utf-8')
    downtype = event.data_match.group(2).decode('utf-8')
    quality = event.data_match.group(3).decode('utf-8')
    intquality = int(quality.replace("p", ""))
    info = aparat_info(videoid)
    videoid = info["uid"]
    link = f"https://www.aparat.com/v/{videoid}"
    title = info["title"]
    viewcount = str(info["visit_cnt"]) + " Views"
    caption = client.getstrings(STRINGS)["videoinfo"].format(link, title, videoid, viewcount, info["like_cnt"], client.functions.convert_time(info["duration"]), info["sender_name"])
    if downtype == "Video":
        await event.edit(client.getstrings(STRINGS)["downvideo"].format(videoid, quality))
        ext = ".mp4"
        filename = info["title"] + ext
        attributes = [types.DocumentAttributeVideo(duration=info["duration"], w=intquality, h=intquality, supports_streaming=True), types.DocumentAttributeFilename(file_name=filename)]
    elif downtype == "Audio":
        await event.edit(client.getstrings(STRINGS)["downaudio"].format(videoid, quality))
        ext = ".mp3"
        filename = info["title"] + ext
        attributes = [types.DocumentAttributeAudio(duration=info["duration"], voice=False, title=info["title"], performer=info["sender_name"]), types.DocumentAttributeFilename(file_name=filename)]
    thumb = event.client.user.PATH + f"Aparatthumb-{title[:10]}.jpg"
    await client.functions.download_file(info["big_poster"], thumb)
    vidurl = ""
    for video in info["file_link_all"]:
        if quality == video["profile"]:
            vidurl = video["urls"][0]
    filename = event.client.user.PATH + f'Aparat-{downtype}-{title[:10]}{ext}'
    callback = client.progress(event, download=True, filename=filename)
    await client.functions.download_file(vidurl, filename, progress_callback=callback)
    callback = client.progress(event, upload=True, filename=filename)
    uploadfile = await event.client.fast.upload(filename, progress_callback=callback)
    await event.client.send_file(event.chat_id, uploadfile, thumb=thumb, attributes=attributes, caption=caption)
    os.remove(filename)
    os.remove(thumb)
    await event.delete()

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
    viewcount = str(info["visit_cnt"]) + " Views"
    caption = client.getstrings(STRINGS)["videoinfo"].format(link, title, videoid, viewcount, info["like_cnt"], client.functions.convert_time(info["duration"]), info["sender_name"])
    thumb = event.client.PATH + f"Aparatthumb-{title[:10]}.jpg"
    await client.functions.download_file(info["big_poster"], thumb)
    send = await event.client.send_file(event.chat_id, thumb, caption=caption)
    description = info["tag_str"]
    desctext = client.getstrings(STRINGS)["description"].format(description)
    if description and len(desctext) < 4096:
        await send.reply(desctext)
    os.remove(thumb)
    await event.delete()

@client.Command(command=r"SAparat (.*)")
async def aparatsearch(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1)[:50]
    message = "@" + client.bot.me.username + " " + "AparatSearch:" + query
    await event.client(functions.messages.SaveDraftRequest(peer=event.chat_id, message=message))
    await event.delete()

@client.Inline(pattern=r"AparatSearch\:(.*)")
async def aparatsearchinline(event):
    query = event.pattern_match.group(1)
    answers = []
    results = aparat_search(query)
    if not results:
        text = client.getstrings(STRINGS)["notsearch"].format(query)
        answer = event.builder.article(
            title="• Not Search Result !!!",
            text=text,
        )
        answers.append(answer)
        return await event.answer(answers)
    for result in results:
        videoid = result["uid"]
        link = f"https://www.aparat.com/v/{videoid}"
        viewcount = str(result["visit_cnt"]) + " Views"
        text = client.getstrings(STRINGS)["searchinfo"].format(link, result["title"], videoid, result["username"], viewcount, client.functions.convert_time(result["duration"]))
        infoshare = f"http://t.me/share/text?text={client.CMD}GAparat+{link}"
        downshare = f"http://t.me/share/text?text={client.CMD}DAparat+{link}"
        buttons = [[Button.url("• Get Info •", url=infoshare)], [Button.url("• Download •", url=downshare)]]
        thumb = types.InputWebDocument(result["big_poster"], 0, "image/jpg", [])
        answer = event.builder.article(
            title=result["title"],
            description=viewcount,
            text=text,
            buttons=buttons,
            thumb=thumb,
        )
        answers.append(answer)
    await event.answer(answers)