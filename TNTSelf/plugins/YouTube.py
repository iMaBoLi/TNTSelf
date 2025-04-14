from TNTSelf import client
from telethon import functions, types, Button
import os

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
            "{CMD}YtVideo <Link>": {
                "Help": "To Download Video",
                "Input": {
                    "<Link>": "Link Of Youtube",
                },
            },
            "{CMD}YtAudio <Link>": {
                "Help": "To Download Audio",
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
    "infoerror": "**{STR} Error In Getting Youtube Info:**\n\n`{}`",
    "linkinv": "**{STR} The Entered Youtube Link** ( `{}` ) **Is Invalid!**",
    "plistlink": "**{STR} The Entered Youtube PlayList Link** ( `{}` ) **Is Not Supported!**",
    "livelink": "**{STR} The Entered Youtube Live Link** ( `{}` ) **Is Not Supported!**",
    "downvideo": "**{STR} Downloadig Video From Youtube ...**\n\n**{STR} Link:** ( `{}` )",
    "downaudio": "**{STR} Downloadig Audio From Youtube ...**\n\n**{STR} Link:** ( `{}` )",
    "caption": "**{STR} Title:** ( `{}` )\n\n**{STR} Uploader:** ( `{}` )\n**{STR} Views:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Comments:** ( `{}` )\n**{STR} Size:** ( `{}` )\n**{STR} Duration:** ( `{}` )",
    "description": "**{STR} Description:** ( `{}` )",
    "soloinfo": "**{STR} Title:** ( {} )\n\n**{STR} Views:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Comments:** ( `{}` )\n**{STR} Duration:** ( `{}` )\n\n**{STR} Uploader:** ( {} )\n**{STR} Followers:** ( `{}` )",
    "plistinfo": "**{STR} Title:** ( {} )\n\n**{STR} Views:** ( `{}` )\n**{STR} Type:** ( `{}` )\n**{STR} Videos:** ( `{}` )\n\n**{STR} Uploader:** ( {} )\n**{STR} Followers:** ( `{}` )",
    "liveinfo": "**{STR} Title:** ( {} )\n\n**{STR} Views:** ( `{}` )\n**{STR} Likes:** ( `{}` )\n**{STR} Comments:** ( `{}` )\n**{STR} Is Live:** ( `YES` )\n\n**{STR} Uploader:** ( {} )\n**{STR} Followers:** ( `{}` )",
    "searchclick": "**{STR} Click To Follow Button To Get Search Results For Query:** ( `{}` )",
    "searchinfo": "**{STR} Link:** ( {} )\n**{STR} Title:** ( `{}` )\n**{STR} Views:** ( `{}` )\n**{STR} Duration:** ( `{}` )",
}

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
    
@client.Command(command="Yt(Video|Audio) (.*)")
async def ytdownloader(event):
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
    ytinfo, type, error = client.functions.yt_info(link, COOKIES)
    if error == "Cookie Error":
        return await event.edit(client.getstrings(STRINGS)["invcookie"])
    elif error != "None":
        return await event.edit(client.getstrings(STRINGS)["infoerror"].format(error))
    if not ytinfo:
        return await event.edit(client.getstrings(STRINGS)["linkinv"].format(link))
    if type == "PlayList":
        return await event.edit(client.getstrings(STRINGS)["plistlink"].format(link))
    if type == "Live":
        return await event.edit(client.getstrings(STRINGS)["livelink"].format(link))
    if downtype == "Video":
        await event.edit(client.getstrings(STRINGS)["downvideo"].format(link))
        file = await client.functions.yt_video(event, link, COOKIES)
        filename = ytinfo["title"] + ".mp4"
        attributes = [types.DocumentAttributeVideo(duration=ytinfo["duration"], w=ytinfo["width"], h=ytinfo["height"], supports_streaming=True), types.DocumentAttributeFilename(file_name=filename)]
    elif downtype == "Audio":
        await event.edit(client.getstrings(STRINGS)["downaudio"].format(link))
        file = await client.functions.yt_audio(event, link, COOKIES)
        filename = ytinfo["title"] + ".mp3"
        attributes = [types.DocumentAttributeAudio(duration=ytinfo["duration"], voice=False, title=ytinfo["title"], performer=ytinfo["uploader"]), types.DocumentAttributeFilename(file_name=filename)]
    thumb = await client.functions.yt_thumb(event, link, COOKIES)
    filesize = os.path.getsize(file)
    filesize = client.functions.convert_bytes(filesize)
    caption = client.getstrings(STRINGS)["caption"].format(ytinfo["title"], ytinfo["uploader"], ytinfo["view_count"], ytinfo["like_count"], ytinfo["comment_count"], filesize, ytinfo["duration_string"])
    callback = event.progress(event, upload=True, filename=filename)
    uploadfile = await event.client.fast.upload(file, progress_callback=callback)
    await event.client.send_file(event.chat_id, uploadfile, thumb=thumb, attributes=attributes, caption=caption)
    os.remove(file)
    os.remove(thumb)
    await event.delete()

@client.Command(command="YtInfo (.*)")
async def ytinfo(event):
    await event.edit(client.STRINGS["wait"])
    COOKIES = event.client.PATH + "youtube-cookies.txt"
    if not os.path.exists(COOKIES):
        info = event.client.DB.get_key("YOUTUBE_COOKIES") or {}
        if not info:
            return await event.edit(client.getstrings(STRINGS)["notcookie"])
        get = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
        await get.download_media(COOKIES)
    link = event.pattern_match.group(1)
    ytinfo, type, error = client.functions.yt_info(link, COOKIES)
    if error == "Cookie Error":
        return await event.edit(client.getstrings(STRINGS)["invcookie"])
    elif error != "None":
        return await event.edit(client.getstrings(STRINGS)["infoerror"].format(error))
    if not ytinfo:
        return await event.edit(client.getstrings(STRINGS)["linkinv"].format(link))
    thumb = await client.functions.yt_thumb(event, link, COOKIES)
    if type == "Solo":
        title = f'[{ytinfo["title"]}]({ytinfo["original_url"]})'
        uploader = f'[{ytinfo["uploader"]}]({ytinfo["channel_url"]})'
        caption = client.getstrings(STRINGS)["soloinfo"].format(title, ytinfo["view_count"], ytinfo["like_count"], ytinfo["comment_count"], ytinfo["duration_string"], uploader, (ytinfo["channel_follower_count"] or 0))
    elif type == "PlayList":
        title = f'[{ytinfo["title"]}]({ytinfo["original_url"]})'
        uploader = f'[{ytinfo["uploader"]}]({ytinfo["channel_url"]})'
        caption = client.getstrings(STRINGS)["plistinfo"].format(title, ytinfo["view_count"], type, ytinfo["playlist_count"], uploader, (ytinfo["channel_follower_count"] or 0))
    elif type == "Live":
        title = f'[{ytinfo["title"]}]({ytinfo["original_url"]})'
        uploader = f'[{ytinfo["uploader"]}]({ytinfo["channel_url"]})'
        caption = client.getstrings(STRINGS)["liveinfo"].format(title, ytinfo["view_count"], ytinfo["like_count"], ytinfo["comment_count"], uploader, (ytinfo["channel_follower_count"] or 0))
    send = await event.client.send_file(event.chat_id, thumb, caption=caption)
    description = ytinfo["description"]
    description = client.getstrings(STRINGS)["description"].format(description)
    if len(description) < 4096:
        await send.reply(description)
    if type == "PlayList":
        links = client.getstrings(STRINGS)["plistlinks"]
        for row, video in enumerate(ytinfo["entries"]):
            link = "https://www.youtube.com/watch?v=" + video["id"]
            links += f"**{row + 1} -** `{link}`\n"
        await send.reply(links)
    os.remove(thumb)
    await event.delete()

@client.Command(command="YtSearch (.*)")
async def ytsearch(event):
    await event.edit(client.STRINGS["wait"])
    COOKIES = event.client.PATH + "youtube-cookies.txt"
    if not os.path.exists(COOKIES):
        info = event.client.DB.get_key("YOUTUBE_COOKIES") or {}
        if not info:
            return await event.edit(client.getstrings(STRINGS)["notcookie"])
        get = await event.client.get_messages(int(info["chat_id"]), ids=int(info["msg_id"]))
        await get.download_media(COOKIES)
    query = event.pattern_match.group(1)[:20]
    message = "@" + client.bot.me.username + " " + "YTSearch:" + query
    await event.client(functions.messages.SaveDraftRequest(peer=event.chat_id, message=message))
    await event.delete()

@client.Inline(pattern="YTSearch\\:(.*)")
async def ytsearchinline(event):
    query = event.pattern_match.group(1)
    COOKIES = event.client.user.PATH + "youtube-cookies.txt"
    answers = []
    searchs, error = client.functions.yt_search(query, COOKIES, limit=20)
    if error == "Cookie Error":
        text = client.getstrings(STRINGS)["invcookie"]
        answer = event.builder.article(
            title="• Cookie Error •",
            text=text,
        )
        answers.append(answer)
    elif error != "None":
        text = client.getstrings(STRINGS)["infoerror"].format(error)
        answer = event.builder.article(
            title="• Error •",
            text=text,
        )
        answers.append(answer)
    else:
        for search in searchs:
            link = search["url"]
            viewcount = str(search["view_count"]) + " Views"
            text = client.getstrings(STRINGS)["searchinfo"].format(link, search["title"], viewcount, client.functions.convert_time(search["duration"]))
            infoshare = f"http://t.me/share/text?text={client.CMD}YtInfo+{link}"
            vidshare = f"http://t.me/share/text?text={client.CMD}YtVideo+{link}"
            audshare = f"http://t.me/share/text?text={client.CMD}YtAudio+{link}"
            buttons = [[Button.url("• Get Info •", url=infoshare)], [Button.url("• Download Video •", url=vidshare)], [Button.url("• Download Audio •", url=audshare)]]
            thumb = types.InputWebDocument(search["thumbnails"][-1]["url"], 0, "image/jpg", [])
            answer = event.builder.article(
                title=search["title"],
                description=viewcount,
                text=text,
                buttons=buttons,
                thumb=thumb,
            )
            answers.append(answer)
    await event.answer(answers)