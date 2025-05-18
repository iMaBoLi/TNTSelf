from TNTSelf import client
from PIL import Image, ImageOps
import os

__NAME__ = "Color Photo"
__INFO__ = {
    "Help": "To Add Color Filters To Photo!",
    "Commands": {
        "{CMD}SColor <Color>": {
            "Help": "To Add Color",
            "Input": {
                "<Color>": "Color For Photo"
            },
            "Reply": [
                "Photo"
            ],
            "Vars": [
                "Red",
                "Blue",
                "Green",
                "Yellow",
                "Purple",
                "Orange",
                "Pink",
                "Gray",
                "Gold"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "color": "**{STR} The Color** ( `{}` ) **Added To Your Photo!**"
}

@client.Command(command="SColor (Red|Blue|Green|Yellow|Purple|Orange|Pink|Gray|Gold)")
async def colorphoto(event):
    await event.edit(client.STRINGS["wait"])
    color = event.pattern_match.group(1).title()
    if reply:= event.checkReply(["Photo"]):
        return await event.edit(reply)
    photo = await event.reply_message.download_media(event.client.PATH)
    newphoto = event.client.PATH + f"ColorPhoto-{str(color)}.jpg"
    img = Image.open(photo).convert("L")
    newimg = ImageOps.colorize(img, black=color.lower(), white="white")
    newimg.save(newphoto)
    caption = client.getstrings(STRINGS)["color"].format(color)
    await event.client.send_file(event.chat_id, newphoto, caption=caption)        
    os.remove(photo)
    os.remove(newphoto)
    await event.delete()
    
@client.Command(command="SColor2 (Red|Blue|Green|Yellow|Purple|Orange|Pink|Gray|Gold)")
async def colorphoto2(event):
    await event.edit(client.STRINGS["wait"])
    color = event.pattern_match.group(1).title()
    if reply:= event.checkReply(["Photo"]):
        return await event.edit(reply)
    photo = await event.reply_message.download_media(event.client.PATH)
    newphoto = event.client.PATH + f"ColorPhoto-{str(color)}.jpg"
    img = Image.open(photo).convert("L")
    newimg = ImageOps.colorize(img, black="black", white=color.lower())
    newimg.save(newphoto)
    caption = client.getstrings(STRINGS)["color"].format(color)
    await event.client.send_file(event.chat_id, newphoto, caption=caption)        
    os.remove(photo)
    os.remove(newphoto)
    await event.delete()