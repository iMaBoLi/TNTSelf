from TNTSelf import client
from PIL import Image, ImageOps
from PIL.ImageFilter import BLUR, CONTOUR, DETAIL, EDGE_ENHANCE_MORE, EMBOSS, SMOOTH_MORE, SHARPEN
import os

__INFO__ = {
    "Category": "Convert",
    "Name": "Bw Photo",
    "Info": {
        "Help": "To Convert Photo To Black White!",
        "Commands": {
            "{CMD}SPBw": {
                "Help": "To Convert Black White",
                "Reply": ["Photo"]
            },
        },
    },
}
client.functions.AddInfo(__INFO__)
__INFO__ = {
    "Category": "Convert",
    "Name": "Filter Photo",
    "Info": {
        "Help": "To Convert Photo Add Filters To Photo!",
        "Commands": {
            "{CMD}SP<Filter>": {
                "Help": "To Add Filters",
                "Input": {
                    "<Filter>": "Filter Name",
                },
                "Reply": ["Photo"],
                "Vars": ["Blur", "Contour", "Detail", "Emboss", "Edge", "Smooth", "Sharpen"]
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "bw": "**{STR} The Photo Converted To Black White!**",
    "filter": "**{STR} The Filter** ( `{}` ) **Added To Your Photo!**"
}

@client.Command(command="SPBw")
async def blackwhite(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["Photo"]):
        return await event.edit(reply)
    photo = await event.reply_message.download_media(event.client.PATH)
    newphoto = event.client.PATH + "BlackWhitePhoto.jpg"
    img = Image.open(photo)
    newimg = ImageOps.grayscale(img)
    newimg.save(newphoto)
    await client.send_file(event.chat_id, newphoto, caption=client.getstrings(STRINGS)["bw"])        
    os.remove(photo)
    os.remove(newphoto)
    await event.delete()

@client.Command(command="SP(Blur|Contour|Detail|Emboss|Edge|Smooth|Sharpen)")
async def filterphoto(event):
    await event.edit(client.STRINGS["wait"])
    mode = event.pattern_match.group(1).title()
    if reply:= event.checkReply(["Photo"]):
        return await event.edit(reply)
    photo = await event.reply_message.download_media(event.client.PATH)
    newphoto = event.client.PATH + f"FilterPhoto-{str(mode)}.jpg"
    MODES = {
        "Blur": BLUR,
        "Contour": CONTOUR,
        "Detail": DETAIL,
        "Emboss": EMBOSS,
        "Edge": EDGE_ENHANCE_MORE,
        "Smooth": SMOOTH_MORE,
        "Sharpen": SHARPEN,
    }
    img = Image.open(photo)
    newimg = img.filter(MODES[mode])
    newimg.save(newphoto)
    await event.client.send_file(event.chat_id, newphoto, caption=client.getstrings(STRINGS)["filter"].format(mode))        
    os.remove(photo)
    os.remove(newphoto)
    await event.delete()
