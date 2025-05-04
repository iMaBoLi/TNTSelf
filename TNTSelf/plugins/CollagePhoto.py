from TNTSelf import client
import os
import secrets
import threading

__INFO__ = {
    "Category": "Convert",
    "Name": "Collage Photo",
    "Info": {
        "Commands": {
            "{CMD}SCollage <Count>": {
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
    "creatingcollage": "**{STR} Download Completed!**\n\n**{STR} Photos Count:** ( `{}` )\n\n`{STR} Creating Collage ...`",
    "createdcollage": "**{STR} Collage Created!**\n**{STR} Photos Count:** ( `{}` )",
    "nophotos": "**{STR} The Photos For Craete Collage Is Not Founded!**",
    "collageerror": "**{STR} Error In Creating Collage:**\n\n( `{}` )"
}

def create_collage_in_background(photos, clgphoto, event, count):
    try:
        collage_maker = client.functions.PhotoCollage(photos, clgphoto)
        collage_maker.create_collage()
        
        caption = client.getstrings(STRINGS)["createdcollage"].format(count)
        callback = event.progress(upload=True)
        
        event.client.loop.create_task(
            event.client.send_file(
                event.chat_id, 
                clgphoto, 
                force_document=True, 
                caption=caption, 
                progress_callback=callback
            )
        )
        
        os.remove(clgphoto)
        for photo in photos:
            os.remove(photo)
            
        event.client.loop.create_task(event.delete())
    except Exception as e:
        error_msg = client.getstrings(STRINGS)["collageerror"].format(str(e))
        event.client.loop.create_task(event.edit(error_msg))

@client.Command(command=r"SCollage (\d*)")
async def collagephoto(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["Photo"]):
        return await event.edit(reply)
    
    count = int(event.pattern_match.group(1))
    count = min(count, 20)
    
    photos = []
    token = secrets.token_hex(nbytes=5)
    
    for i in range(count):
        getmsg = await event.client.get_messages(event.chat_id, ids=(event.reply_message.id + i))
        if getmsg and getmsg.media and "Photo" in getmsg.mediatype():
            pdown = event.client.PATH + f"ClgPhoto-{token}-{str(i)}"
            photo = await getmsg.download_media(pdown)
            photos.append(photo)
    
    if not photos:
        return await event.edit(client.getstrings(STRINGS)["nophotos"])
    
    await event.edit(client.getstrings(STRINGS)["creatingcollage"].format(len(photos)))
    
    clgphoto = event.client.PATH + f"CollagePhoto-{token}.png"
    
    threading.Thread(
        target=create_collage_in_background,
        args=(photos, clgphoto, event, len(photos)),
        daemon=True
    ).start()