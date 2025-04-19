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
    "infoerror": "**{STR} Error In Getting Youtube Info:**\n\n`{}`",
    "linkinv": "**{STR} The Entered Youtube Link** ( `{}` ) **Is Invalid!**",
    "plistlink": "**{STR} The Entered Youtube PlayList Link** ( `{}` ) **Is Not Supported!**",
    "livelink": "**{STR} The Entered Youtube Live Link** ( `{}` ) **Is Not Supported!**",
    "downvideo": "**{STR} Downloadig Video From Youtube ...**\n\n**{STR} Link:** ( `{}` )",
    "downaudio": "**{STR} Downloadig Audio From Youtube ...**\n\n**{STR} Link:** ( `{}` )",
    "caption": "**{STR} Title:** ( `{}` )\n\n**{STR} Uploader:** ( `{}` )\n**{STR} Views:** ( `{}` )\n**{STR} Size:** ( `{}` )\n**{STR} Duration:** ( `{}` )",
    "description": "**{STR} Description:** ( `{}` )",
    "soloinfo": "**{STR} Title:** ( {} )\n\n**{STR} Views:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n\n**{STR} Uploader:** ( {} )",
    "plistinfo": "**{STR} Title:** ( {} )\n\n**{STR} Views:** ( `{}` )\n**{STR} Type:** ( `{}` )\n**{STR} Videos:** ( `{}` )\n\n**{STR} Uploader:** ( {} )",
    "liveinfo": "**{STR} Title:** ( {} )\n\n**{STR} Views:** ( `{}` )\n**{STR} Is Live:** ( `YES` )\n\n**{STR} Uploader:** ( {} )",
    "searchclick": "**{STR} Click To Follow Button To Get Search Results For Query:** ( `{}` )",
    "searchinfo": "**{STR} Link:** ( {} )\n**{STR} Title:** ( `{}` )\n**{STR} Views:** ( `{}` )\n**{STR} Duration:** ( `{}` )",
}

def aparat_search(query):
    nquery = quote(query)
    url = f"https://www.aparat.com/etc/api/videoBySearch/text/{nquery}/perpage/10"
    result = requests.get(url)
    result = result.json()
    videos = result.get("videobysearch", None)
    return videos
    
@client.Command(command="Aparat(Video|Audio) (.*)")
async def aparatdownloader(event):
    await event.edit(client.STRINGS["wait"])
    COOKIES = event.client.PATH + "youtube-cookies.txt"
    if not os.path.exists(COOKIES):
        info = event.client.DB.get_key("YOUTUBE_COOKIES") or {}
        if not info:
            return await event.edit(client.getstrings(STRINGS)["notcookie"])
        get = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
        await get.download_media(COOKIES)
    downtype = event.pattern_match.group(1).title()
    link = event.pattern_match.group(2)
    aparatinfo, type, error = client.functions.aparat_info(link, COOKIES)
    if error == "Cookie Error":
        return await event.edit(client.getstrings(STRINGS)["invcookie"])
    elif error != "None":
        return await event.edit(client.getstrings(STRINGS)["infoerror"].format(error))
    if not aparatinfo:
        return await event.edit(client.getstrings(STRINGS)["linkinv"].format(link))
    if type == "PlayList":
        return await event.edit(client.getstrings(STRINGS)["plistlink"].format(link))
    if type == "Live":
        return await event.edit(client.getstrings(STRINGS)["livelink"].format(link))
    if downtype == "Video":
        await event.edit(client.getstrings(STRINGS)["downvideo"].format(link))
        file = await client.functions.aparat_video(event, link, COOKIES)
        filename = aparatinfo["title"] + ".mp4"
        attributes = [types.DocumentAttributeVideo(duration=aparatinfo["duration"], w=aparatinfo["width"], h=aparatinfo["height"], supports_streaming=True), types.DocumentAttributeFilename(file_name=filename)]
    elif downtype == "Audio":
        await event.edit(client.getstrings(STRINGS)["downaudio"].format(link))
        file = await client.functions.aparat_audio(event, link, COOKIES)
        filename = aparatinfo["title"] + ".mp3"
        attributes = [types.DocumentAttributeAudio(duration=aparatinfo["duration"], voice=False, title=aparatinfo["title"], performer=aparatinfo["uploader"]), types.DocumentAttributeFilename(file_name=filename)]
    thumb = await client.functions.aparat_thumb(event, aparatinfo)
    filesize = os.path.getsize(file)
    filesize = client.functions.convert_baparates(filesize)
    caption = client.getstrings(STRINGS)["caption"].format(aparatinfo["title"], aparatinfo["uploader"], aparatinfo["view_count"], filesize, client.functions.convert_time(aparatinfo["duration"]))
    callback = event.progress(event, upload=True, filename=filename)
    uploadfile = await event.client.fast.upload(file, progress_callback=callback)
    await event.client.send_file(event.chat_id, uploadfile, thumb=thumb, attributes=attributes, caption=caption)
    os.remove(file)
    os.remove(thumb)
    await event.delete()

@client.Command(command="AparatInfo (.*)")
async def aparatinfo(event):
    await event.edit(client.STRINGS["wait"])
    COOKIES = event.client.PATH + "youtube-cookies.txt"
    if not os.path.exists(COOKIES):
        info = event.client.DB.get_key("YOUTUBE_COOKIES") or {}
        if not info:
            return await event.edit(client.getstrings(STRINGS)["notcookie"])
        get = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
        await get.download_media(COOKIES)
    link = event.pattern_match.group(1)
    aparatinfo, type, error = client.functions.aparat_info(link, COOKIES)
    if error == "Cookie Error":
        return await event.edit(client.getstrings(STRINGS)["invcookie"])
    elif error != "None":
        return await event.edit(client.getstrings(STRINGS)["infoerror"].format(error))
    if not aparatinfo:
        return await event.edit(client.getstrings(STRINGS)["linkinv"].format(link))
    thumb = await client.functions.aparat_thumb(event, aparatinfo)
    if type == "Solo":
        title = f'[{aparatinfo["title"]}]({aparatinfo["url"]})'
        uploader = f'[{aparatinfo["uploader"]}]({aparatinfo["channel_url"]})'
        caption = client.getstrings(STRINGS)["soloinfo"].format(title, aparatinfo["view_count"], client.functions.convert_time(aparatinfo["duration"]), uploader)
    elif type == "PlayList":
        title = f'[{aparatinfo["title"]}]({aparatinfo["url"]})'
        uploader = f'[{aparatinfo["uploader"]}]({aparatinfo["channel_url"]})'
        caption = client.getstrings(STRINGS)["plistinfo"].format(title, aparatinfo["view_count"], type, aparatinfo["playlist_count"], uploader)
    elif type == "Live":
        title = f'[{aparatinfo["title"]}]({aparatinfo["url"]})'
        uploader = f'[{aparatinfo["uploader"]}]({aparatinfo["channel_url"]})'
        caption = client.getstrings(STRINGS)["liveinfo"].format(title, aparatinfo["view_count"], uploader)
    send = await event.client.send_file(event.chat_id, thumb, caption=caption)
    description = aparatinfo["description"]
    desctext = client.getstrings(STRINGS)["description"].format(description)
    if description and len(desctext) < 4096:
        await send.reply(desctext)
    if type == "PlayList":
        links = client.getstrings(STRINGS)["plistlinks"]
        for row, video in enumerate(aparatinfo["entries"]):
            link = "https://www.youtube.com/watch?v=" + video["id"]
            links += f"**{row + 1} -** `{link}`\n"
        await send.reply(links)
    os.remove(thumb)
    await event.delete()

@client.Command(command="SAparat (.*)")
async def aparatsearch(event):
    await event.edit(client.STRINGS["wait"])
    query = event.pattern_match.group(1)[:50]
    message = "@" + client.bot.me.username + " " + "AparatSearch:" + query
    await event.client(functions.messages.SaveDraftRequest(peer=event.chat_id, message=message))
    await event.delete()

@client.Inline(pattern="AparatSearch\\:(.*)")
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
        videoid = result["id"]
        link = result["frame"]
        viewcount = str(result["visit_cnt"]) + " Views"
        text = client.getstrings(STRINGS)["searchinfo"].format(link, result["title"], viewcount, client.functions.convert_time(result["duration"]))
        infoshare = f"http://t.me/share/text?text={client.CMD}AparatInfo+{link}"
        vidshare = f"http://t.me/share/text?text={client.CMD}AparatVideo+{link}"
        audshare = f"http://t.me/share/text?text={client.CMD}AparatAudio+{link}"
        buttons = [[Button.url("• Get Info •", url=infoshare)], [Button.url("• Download Video •", url=vidshare)], [Button.url("• Download Audio •", url=audshare)]]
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