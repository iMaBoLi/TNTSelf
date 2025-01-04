from TNTSelf import client
from PIL import Image
import os

__INFO__ = {
    "Category": "Convert",
    "Name": "Convert Photo",
    "Info": {
        "Help": "To Convert Your Photo Formats!",
        "Commands": {
            "{CMD}ToPhoto": {
                "Help": "Sticker To Photo",
                "Reply": ["Sticker"],
            },
            "{CMD}ToSticker": {
                "Help": "Photo To Sticker",
                "Reply": ["Photo"],
            },
            "{CMD}ToJPG": {
                "Help": "PNG Photo To JPG",
                "Reply": ["PNG Photo"],
            },
            "{CMD}ToPNG": {
                "Help": "JPG Photo To PNG",
                "Reply": ["JPG Photo"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "tophoto": "**{STR} The Sticker Converted To Photo!**",
    "tojpg": "**{STR} The PNG Photo Converted To JPG Photo!**",
    "topng": "**{STR} The JPG Photo Converted To PNG Photo!**"
}

@client.Command(command="ToPhoto")
async def tophoto(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["Sticker"]):
        return await event.edit(reply)
    sticker = await event.reply_message.download_media(event.client.PATH)
    photo = event.client.PATH + "StickerToPhoto.jpg"
    img = Image.open(sticker).convert("RGB")
    img.save(photo, format="jpeg")  
    await event.client.send_file(event.chat_id, photo, caption=client.getstrings(STRINGS)["tophoto"])
    os.remove(sticker)
    os.remove(photo)
    await event.delete()

@client.Command(command="ToSticker")
async def tosticker(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["Photo"]):
        return await event.edit(reply)
    photo = await event.reply_message.download_media(event.client.PATH)
    sticker = event.client.PATH + "PhotoToSticker.webp"
    img = Image.open(photo).convert("RGB")
    img.save(sticker, format="webp")  
    await event.client.send_file(event.chat_id, sticker)
    os.remove(photo)
    os.remove(sticker)
    await event.delete()

@client.Command(command="ToJPG")
async def tojpg(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["PNG Photo"]):
        return await event.edit(reply)
    photo = await event.reply_message.download_media(event.client.PATH)
    newphoto = event.client.PATH + "PngToJpg.jpg"
    img = Image.open(photo).convert("RGB")
    img.save(newphoto, format="jpeg")  
    await event.client.send_file(event.chat_id, newphoto, caption=client.getstrings(STRINGS)["tophoto"])
    os.remove(photo)
    os.remove(newphoto)
    await event.delete()
    
@client.Command(command="ToPNG")
async def topng(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["JPG Photo"]):
        return await event.edit(reply)
    photo = await event.reply_message.download_media(event.client.PATH)
    newphoto = event.client.PATH + "JpgToPng.png"
    img = Image.open(photo).convert("RGBA")
    img.save(newphoto, format="png")  
    await event.client.send_file(event.chat_id, newphoto, caption=client.getstrings(STRINGS)["tophoto"], force_document=True)
    os.remove(photo)
    os.remove(newphoto)
    await event.delete()