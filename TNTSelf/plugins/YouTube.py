from TNTSelf import client
from telethon import functions, types, Button
import os
import asyncio
import time
import re
import secrets

__INFO__ = {
    "Category": "Usage",
    "Name": "Youtube",
    "Info": {
        "Help": "To Download And Search On Youtube!",
        "Commands": {
            "{CMD}SetYTCookie":  {
                "Help": "To Set Youtube Cookie File",
                "Reply": ["TXT File"],
            },
            "{CMD}YtSearch <Text>": {
                "Help": "To Search On Youtube",
                "Input": {
                    "<Text>": "Query For Search",
                },
            },
            "{CMD}YtDown <Link>": {
                "Help": "To Download Video Or Audio",
                "Input": {
                    "<Link>": "Link Of Youtube",
                },
            },
            "{CMD}YtInfo <Link>": {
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
    "savecookie": "**{STR} The Youtube Cookie File Has Been Saved!**",
    "notcookie": "**{STR} The Youtube Cookie File Is Not Saved!**",
    "invcookie": "**{STR} The Youtube Cookie File Is Invalid!**",
    "notytlink": "**{STR} The Entered Link** ( `{}` ) **Is Not Youtube Link!**",
    "infoerror": "**{STR} Error In Getting Youtube Info:**\n\n`{}`",
    "linkinv": "**{STR} The Entered Youtube Link** ( `{}` ) **Is Invalid!**",
    "notinfo": "**{STR} The Youtube Information For Link** ( `{}` ) **Is Not Founded!**",
    "notsupport": "**{STR} The Entered Youtube {} Link** ( `{}` ) **Is Not Supported!**",
    "notytlink": "**{STR} The Entered Youtube Link** ( `{}` ) **Is Not Formats For Download!**",
    "plistlink": "**{STR} The Entered Youtube PlayList Link** ( `{}` ) **Is Not Supported!**",
    "livelink": "**{STR} The Entered Youtube Live Link** ( `{}` ) **Is Not Supported!**",
    "downvideo": "**{STR} Downloadig Video From Youtube ...**\n\n**{STR} VideoID:** ( `{}` )",
    "downaudio": "**{STR} Downloadig Audio From Youtube ...**\n\n**{STR} VideoID:** ( `{}` )",
    "mergtext": "**{STR} Download Youtube {}** ( `{}` ) **Completed!**\n\n`{STR} Merging ...`",
    "downcompleted": "**{STR} The Download And Send Youtube Content Successfully Completed!**",
    "notdownload": "**{STR} The Download Youtube Content Is Not Completed!**\n\n**{STR} VideoID:** ( `{}` )\n**{STR} Quality:** ( `{}` )",
    "caption": "**{STR} Title:** ( `{}` )\n\n**{STR} Uploader:** ( `{}` )\n**{STR} Views:** ( `{}` )\n**{STR} Size:** ( `{}` )\n**{STR} Duration:** ( `{}` )",
    "description": "**{STR} Video Description:** ( `{}` )",
    "videoinfo": "**{STR} Title:** ( {} )\n\n**{STR} ID:** ( `{}` )\n**{STR} Views:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Comments:** ( `{}` )\n**{STR} Publish Time:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n\n**{STR} Uploader:** ( {} )",
    "plistinfo": "**{STR} Title:** ( {} )\n\n**{STR} ID:** ( `{}` )\n**{STR} Views:** ( `{}` )\n**{STR} Type:** ( `{}` )\n**{STR} Videos:** ( `{}` )\n\n**{STR} Uploader:** ( {} )",
    "liveinfo": "**{STR} Title:** ( {} )\n\n**{STR} ID:** ( `{}` )\n**{STR} Views:** ( `{}` - `{}` )\n**{STR} Is Live:** ( `YES` )\n**{STR} Likes:** ( `{}` )\n**{STR} Publish Time:** ( `{}` )\n\n**{STR} Uploader:** ( {} )",
    "plistlinks": "**{STR} The PlayList Video Links:**\n\n",
    "notsearch": "**{STR} The Youtube Results For Query** ( `{}` ) **Is Not Founded!**",
    "searchinfo": "**{STR} Link:** ( {} )\n\n**{STR} Title:** ( `{}` )\n**{STR} Views:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n**{STR} Uploader:** ( `{}` )\n\n**[{STR} Get Full Info]({})  -  [{STR} Downlaod]({})**",
    "searchs": "**__{STR} The Youtube Contents Search For Query**__ ( `{}` ) **__Is Sended!**__",
}

YTREGEX = re.compile(
    r"""(?x)
    (?:https?:\/\/)?
    (?:www\.)?
    (?:m\.)?
    (?:youtube\.com|youtu\.be)\/
    (?:
        (?:watch\?v=|
        embed\/|
        v\/|
        shorts\/|
        live\/|
        playlist\?list=|
        @[\w\-]+\/live)
    )?
    ([\w\-]{11,})
    """
)

YTINFOS = {}

@client.Command(command="SetYTCookie")
async def setytcookie(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["TXT File"]):
        return await event.edit(reply)
    info = await event.reply_message.save()
    event.client.DB.set_key("YOUTUBE_COOKIES", info)
    COOKIES = event.client.PATH + "youtube-cookies.txt"
    await event.client.download_media(event.reply_message, COOKIES)
    await event.edit(client.getstrings(STRINGS)["savecookie"])  

@client.Command(command="YtDown (.*)")
async def ytdown(event):
    await event.edit(client.STRINGS["wait"])
    link = event.pattern_match.group(1)
    checklink = YTREGEX.search(link)
    if not checklink:
        return await event.edit(client.getstrings(STRINGS)["notytlink"].format(link))
    COOKIES = event.client.PATH + "youtube-cookies.txt"
    if not os.path.exists(COOKIES):
        info = event.client.DB.get_key("YOUTUBE_COOKIES") or {}
        if not info:
            return await event.edit(client.getstrings(STRINGS)["notcookie"])
        get = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
        await get.download_media(COOKIES)
    ytinfo, error = client.functions.yt_info(link, COOKIES)
    if error == "Cookie":
        text = client.getstrings(STRINGS)["invcookie"]
        return await event.edit(text)
    elif error == "Link":
        text = client.getstrings(STRINGS)["linkinv"].format(link)
        return await event.edit(text)
    elif error != "Empty":
        text = client.getstrings(STRINGS)["infoerror"].format(error)
        return await event.edit(text)
    elif not ytinfo:
        text = client.getstrings(STRINGS)["notinfo"].format(link)
        return await event.edit(text)
    if ytinfo["type"] in ["PlayList", "Live"]:
        text = client.getstrings(STRINGS)["notsupport"].format(ytinfo["type"], link)
        return await event.edit(text)
        
    videoid = ytinfo["id"]

    YTINFOS[videoid] = ytinfo
    
    res = await event.client.inline_query(client.bot.me.username, f"YouTubeDownload:{videoid}:{event.chat_id}")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern=r"YouTubeDownload\:(.*)\:(.*)")
async def youtubedowninline(event):
    videoid = event.pattern_match.group(1)
    chatid = event.pattern_match.group(2)
    ytinfo = YTINFOS[videoid]
    if not videoid:
        text = client.getstrings(STRINGS)["notinfo"].format(videoid)
        answer = event.builder.article(
            title="• Not Youtube Info! •",
            text=text,
        )
        await event.answer([answer])

    buttons = []
    
    videobuttons = []
    for vquality in ytinfo["video_formats"]:
        if len(vquality) > 6:
            continue
        formatid = ytinfo["video_formats"][vquality]["format_id"]
        filesize = client.functions.convert_bytes(ytinfo["video_formats"][vquality]["filesize"])
        name = f"• {vquality} ( {filesize} ) •"
        data = f"YTD:V:{videoid}:{chatid}:{vquality}"
        videobuttons.append(Button.inline(name, data))
    if videobuttons:
        videobuttons = list(client.functions.chunks(videobuttons, 2))
        buttons += videobuttons

    SPACE = "┈━━══━━┈"
    buttons.append([Button.inline(SPACE, "Empty")])

    audiobuttons = []
    for aquality in ytinfo["audio_formats"]:
        if len(aquality.split(",")) >= 2:
            continue
        formatid = ytinfo["audio_formats"][aquality]["format_id"]
        filesize = client.functions.convert_bytes(ytinfo["audio_formats"][aquality]["filesize"])
        name = f"• {aquality} ( {filesize} ) •"
        data = f"YTD:A:{videoid}:{chatid}:{aquality}"
        audiobuttons.append(Button.inline(name, data))
    if audiobuttons:
        audiobuttons = list(client.functions.chunks(audiobuttons, 2))
        buttons += audiobuttons
        
    answer = event.builder.article(
        title="• Not Youtube Info! •",
        text="Number 1",
        buttons=buttons,
    )
    await event.answer([answer])

    if buttons:
        thumburl = ytinfo["thumbnail"] if ytinfo.get("thumbnail") else ytinfo["thumbnails"][-1]["url"]

        title = f'[{ytinfo["title"]}]({ytinfo["original_url"]})'
        uploader = f'[{ytinfo["uploader"]}]({ytinfo["channel_url"]})'
        published = client.functions.convert_time(time.time() - ytinfo["timestamp"])
        caption = client.getstrings(STRINGS)["videoinfo"].format(title, ytinfo["id"], ytinfo["view_count"], ytinfo["like_count"], ytinfo["comment_count"], published, client.functions.convert_time(ytinfo["duration"]), uploader)
    
        token = secrets.token_hex(nbytes=5)

        thumb = event.client.user.PATH + "youtube/" + f'YTTHUMB-{token}-{ytinfo["id"]}.jpg'
        thumburl = ytinfo["thumbnail"] if ytinfo.get("thumbnail") else ytinfo["thumbnails"][-1]["url"]
        await client.functions.download_file(thumburl, thumb)

        answer = event.builder.photo(
            thumb,
            text=caption,
            buttons=buttons,
        )
        await event.answer([answer])
    else:
        text = client.getstrings(STRINGS)["notformat"].format(videoid)
        answer = event.builder.article(
            title="• Not Format For Download! •",
            text=text,
        )
        await event.answer([answer])
    text = client.getstrings(STRINGS)["notinfo"].format(videoid)
    answer = event.builder.article(
            title="• Not Youtube Info! •",
            text=text,
            buttons=buttons,
        )
    await event.answer([answer])
        
@client.Callback(data=r"YTD\:(.*)\:(.*)\:(.*)\:(.*)")
async def ytdownbuttons(event):
    downtype = event.data_match.group(1).decode('utf-8')
    videoid = event.data_match.group(2).decode('utf-8')
    chatid = int(event.data_match.group(3).decode('utf-8'))
    quality = event.data_match.group(4).decode('utf-8')
    
    await event.edit(client.STRINGS["wait"])
    
    COOKIES = event.client.user.PATH + "youtube-cookies.txt"
    ytinfo = YTINFOS[videoid]
    if not ytinfo:
        ytinfo, _ = client.functions.yt_info(videoid, COOKIES)
        YTINFOS[videoid] = ytinfo
    
    if downtype == "V":
        formatinfo = ytinfo["video_formats"][quality]
        formatid = formatinfo["format_id"]
    elif downtype == "A":
        formatinfo = ytinfo["audio_formats"][quality]
        formatid = formatinfo["format_id"]

    token = secrets.token_hex(nbytes=5)

    thumb = event.client.user.PATH + "youtube/" + f'YTTHUMB-{token}-{ytinfo["id"]}.jpg'
    thumburl = f"https://img.youtube.com/vi/{videoid}/0.jpg"
    await client.functions.download_file(thumburl, thumb)

    title = f'[{ytinfo["title"]}]({ytinfo["original_url"]})'
    uploader = f'[{ytinfo["uploader"]}]({ytinfo["channel_url"]})'
    published = client.functions.convert_time(time.time() - ytinfo["timestamp"])
    caption = client.getstrings(STRINGS)["videoinfo"].format(title, ytinfo["id"], ytinfo["view_count"], ytinfo["like_count"], ytinfo["comment_count"], published, client.functions.convert_time(ytinfo["duration"]), uploader)
    
    if downtype == "V":
        await event.edit(client.getstrings(STRINGS)["downvideo"].format(videoid))
        event.mergtext = client.getstrings(STRINGS)["mergtext"].format("Video", ytinfo["title"])
        outfile = event.client.user.PATH + "youtube/" + f"{token}-{videoid}-{quality}.mp4"
        downfile = await client.functions.yt_download(videoid, formatid, outfile, COOKIES, event)
        filename = ytinfo["title"] + ".mp4"
        attributes = [types.DocumentAttributeVideo(duration=ytinfo["duration"], w=formatinfo["width"], h=formatinfo["height"], supports_streaming=True), types.DocumentAttributeFilename(file_name=filename)]
    elif downtype == "A":
        await event.edit(client.getstrings(STRINGS)["downaudio"].format(videoid))
        event.mergtext = client.getstrings(STRINGS)["mergtext"].format("Audio", ytinfo["title"])
        outfile = event.client.user.PATH + "youtube/" + f"{token}-{videoid}-{quality}.mp3"
        downfile = await client.functions.yt_download(videoid, formatid, outfile, COOKIES, event)
        filename = ytinfo["title"] + ".mp3"
        attributes = [types.DocumentAttributeAudio(duration=ytinfo["duration"], voice=False, title=ytinfo["title"], performer=ytinfo["uploader"]), types.DocumentAttributeFilename(file_name=filename)]
    
    if downfile:
        callback = client.progress(event, upload=True, filename=filename)
        uploadfile = await event.client.user.fast.upload(downfile, progress_callback=callback)
        await event.client.user.send_file(chatid, uploadfile, thumb=thumb, attributes=attributes, caption=caption)
        os.remove(downfile)
        os.remove(thumb)
        await event.edit(client.getstrings(STRINGS)["downcompleted"])
    else:
        await event.edit(client.getstrings(STRINGS)["notdownload"].format(videoid, quality))

@client.Command(command="YtInfo (.*)")
async def ytinfo(event):
    await event.edit(client.STRINGS["wait"])
    link = event.pattern_match.group(1)
    checklink = YTREGEX.search(link)
    if not checklink:
        return await event.edit(client.getstrings(STRINGS)["notytlink"].format(link))
    COOKIES = event.client.PATH + "youtube-cookies.txt"
    if not os.path.exists(COOKIES):
        info = event.client.DB.get_key("YOUTUBE_COOKIES") or {}
        if not info:
            return await event.edit(client.getstrings(STRINGS)["notcookie"])
        get = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
        await get.download_media(COOKIES)
    ytinfo, error = client.functions.yt_info(link, COOKIES)
    if error == "Cookie":
        return await event.edit(client.getstrings(STRINGS)["invcookie"])
    elif error != "Empty":
        return await event.edit(client.getstrings(STRINGS)["infoerror"].format(error))
    if not ytinfo:
        return await event.edit(client.getstrings(STRINGS)["linkinv"].format(link))
    YTINFOS[ytinfo["id"]] = ytinfo
    token = secrets.token_hex(nbytes=5)
    thumb = event.client.PATH + "youtube/" + f'YTTHUMB-{token}-{ytinfo["id"]}.jpg'
    thumburl = ytinfo["thumbnail"] if ytinfo.get("thumbnail") else ytinfo["thumbnails"][-1]["url"]
    await client.functions.download_file(thumburl, thumb)
    title = f'[{ytinfo["title"]}]({ytinfo["original_url"]})'
    uploader = f'[{ytinfo["uploader"]}]({ytinfo["channel_url"]})'
    if ytinfo["type"] == "Solo":
        published = client.functions.convert_time(time.time() - ytinfo["timestamp"])
        caption = client.getstrings(STRINGS)["videoinfo"].format(title, ytinfo["id"], ytinfo["view_count"], ytinfo["like_count"], ytinfo["comment_count"], published, client.functions.convert_time(ytinfo["duration"]), uploader)
    elif ytinfo["type"] == "PlayList":
        caption = client.getstrings(STRINGS)["plistinfo"].format(title, ytinfo["id"], ytinfo["view_count"], ytinfo["type"], ytinfo["playlist_count"], uploader)
    elif ytinfo["type"] == "Live":
        published = client.functions.convert_time(time.time() - ytinfo["release_timestamp"])
        caption = client.getstrings(STRINGS)["liveinfo"].format(title, ytinfo["id"], ytinfo["view_count"], ytinfo["concurrent_view_count"], ytinfo["like_count"], published, uploader)
    send = await event.client.send_file(event.chat_id, thumb, caption=caption)
    if ytinfo["description"]:
        description = str(ytinfo["description"])[:3000]
        desctext = client.getstrings(STRINGS)["description"].format(description)
        await send.reply(desctext)
    if ytinfo["type"] == "PlayList":
        links = client.getstrings(STRINGS)["plistlinks"]
        for row, video in enumerate(ytinfo["entries"]):
            link = video["original_url"]
            title = video["title"]
            links += f"**{row + 1} -** ( [`{link}`] - `{title}` )\n\n"
        await send.reply(links)
    os.remove(thumb)
    await event.delete()

@client.Command(command="YtSearch (.*)")
async def youtubesearch(event):
    await event.edit(client.STRINGS["wait"])
    COOKIES = event.client.PATH + "youtube-cookies.txt"
    if not os.path.exists(COOKIES):
        info = event.client.DB.get_key("YOUTUBE_COOKIES") or {}
        if not info:
            return await event.edit(client.getstrings(STRINGS)["notcookie"])
        get = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
        await get.download_media(COOKIES)
    query = event.pattern_match.group(1)
    searchs, error = client.functions.yt_search(query, 20, COOKIES)
    if error == "Cookie":
        text = client.getstrings(STRINGS)["invcookie"]
        return await event.edit(text)
    elif error != "Empty":
        text = client.getstrings(STRINGS)["infoerror"].format(error)
        return await event.edit(text)
    elif not searchs:
        text = client.getstrings(STRINGS)["notsearch"].format(query)
        return await event.edit(text)
    else:
        medias = []
        for search in searchs[:10]:
            link = search["url"]
            
            viewcount = "{:,}".format(search["view_count"]) + " views"
            infoshare = f"http://t.me/share/text?text={client.CMD}YtInfo+{link}"
            downshare = f"http://t.me/share/text?text={client.CMD}YtDown+{link}"
            caption = client.getstrings(STRINGS)["searchinfo"].format(link, search["title"], viewcount, client.functions.convert_time(search["duration"]), search["uploader"], infoshare, downshare)

            token = secrets.token_hex(nbytes=5)

            thumb = event.client.PATH + "youtube/" + f'YTTHUMB-{token}-{search["id"]}.jpg'
            thumburl = search["thumbnail"] if search.get("thumbnail") else search["thumbnails"][-1]["url"]
            await client.functions.download_file(thumburl, thumb)
    
            medias.append({"image": thumb, "caption": caption})
    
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