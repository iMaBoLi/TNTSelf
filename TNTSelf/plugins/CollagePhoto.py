from TNTSelf import client
import os
import secrets
import threading
import asyncio
import concurrent.futures

__INFO__ = {
    "Category": "Convert",
    "Name": "Collage Photo",
    "Info": {
        "Help": "To Create Collage Photo For Your Photos!",
        "Commands": {
            "{CMD}SCollage <Count>": {
                "Help": "To Create Collage",
                "Input": {
                    "<Count>": "Number For Photos",
                },
                "Reply": ["Photo"]
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "downphotos": "**{STR} Downloading Selected Photos ...**",
    "creatingcollage": "**{STR} The Download Photos Completed!**\n\n**{STR} Photos Count:** ( `{}` )\n\n`{STR} Creating Collage ...`",
    "createdcollage": "**{STR} The Collage Photo Is Created For Your Selected Photos!**\n\n**{STR} Photos Count:** ( `{}` )",
    "error": "**{STR} An error occurred while creating the collage: {}**",
}

task_queue = asyncio.Queue()

async def process_queue():
    while True:
        event = await task_queue.get()
        try:
            await createcollage(event)
        except Exception as e:
            exc_type, exc_obj, exc_tb = traceback.sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            func_name = exc_tb.tb_frame.f_code.co_name
            line_no = exc_tb.tb_lineno
            error_msg = f"Error: {str(e)}\nFile: {fname}\nFunction: {func_name}\nLine: {line_no}"
            await event.edit(client.getstrings(STRINGS)["error"].format(error_msg))
        finally:
            task_queue.task_done()

@client.Command(command=r"SCollage (\d*)")
async def collagephoto(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    
    await task_queue.put(event)
    # شروع پردازش صف اگه هنوز شروع نشده
    if not hasattr(client, '_queue_task'):
        client._queue_task = event.client.loop.create_task(process_queue())

async def createcollage(event):
    try:
        count = int(event.pattern_match.group(1))
        count = min(count, 50)  # محدود کردن تعداد به 50
        await event.edit(client.getstrings(STRINGS)["downphotos"])

        photos = []
        token = secrets.token_hex(nbytes=5)

        # دانلود عکس‌ها
        for i in range(count):
            getmsg = await event.client.get_messages(event.chat_id, ids=(event.reply_message.id + i))
            if getmsg and getmsg.media and "Photo" in getmsg.mediatype():
                pdown = event.client.PATH + f"ClgPhoto-{token}-{str(i)}"
                photo = await getmsg.download_media(pdown)
                photos.append(photo)

        await event.edit(client.getstrings(STRINGS)["creatingcollage"].format(len(photos)))

        # ساخت کلاژ
        clgphoto = event.client.PATH + f"CollagePhoto-{token}.png"
        collage_maker = client.functions.PhotoCollage(photos, clgphoto)
        collage_maker.create_collage()

        # آپلود کلاژ
        callback = event.progress(upload=True, filename=clgphoto)
        caption = client.getstrings(STRINGS)["createdcollage"].format(len(photos))
        await event.client.send_file(event.chat_id, clgphoto, force_document=True, caption=caption, progress_callback=callback)

    except Exception as e:
        await event.edit(client.getstrings(STRINGS)["error"].format(str(e)))
    
    finally:
        # پاک‌سازی فایل‌ها
        try:
            if os.path.exists(clgphoto):
                os.remove(clgphoto)
            for photo in photos:
                if os.path.exists(photo):
                    os.remove(photo)
        except:
            pass
        await event.delete()