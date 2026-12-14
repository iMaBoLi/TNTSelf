from TNTSelf import client
from PIL import Image, ImageOps
import asyncio
import os
import secrets

__NAME__ = "ReSize Photo"
__INFO__ = {
    "Help": "To ReSize And Setting Size For Your Photos!",
    "Commands": {
        "{CMD}SReSize <Width>-<Height>": {
            "Help": "To ReSize Photo",
            "Input": {
                "<Width>": "Width Size",
                "<Height>": "Height Size"
            },
            "Reply": [
                "Photo"
            ]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "badsize": "**{STR} Width And Height Must Be Between 1 And {}!**",
    "resizephoto": "**{STR} The Photo Has Been Resized Successfully!**\n\n**{STR} Width:** ( `{}` )\n**{STR} Height:** ( `{}` )",
}

MAX_SIDE = 8000

def resize_image(input_path, output_path, new_width, new_height):
    with Image.open(input_path) as source:
        img = ImageOps.exif_transpose(source).convert("RGB")
    original_width, original_height = img.size
    aspect_ratio = min(new_width / original_width, new_height / original_height)
    final_width = max(1, int(original_width * aspect_ratio))
    final_height = max(1, int(original_height * aspect_ratio))
    resized_img = img.resize((final_width, final_height), Image.LANCZOS)
    new_img = Image.new("RGB", (new_width, new_height), (255, 255, 255))
    offset = ((new_width - final_width) // 2, (new_height - final_height) // 2)
    new_img.paste(resized_img, offset)
    new_img.save(output_path, format="PNG")

@client.Command(command=r"SSize (\d+)\-(\d+)")
async def resizephoto(event):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    width = int(event.pattern_match.group(1))
    height = int(event.pattern_match.group(2))
    if not (1 <= width <= MAX_SIDE and 1 <= height <= MAX_SIDE):
        return await event.edit(client.getstrings(STRINGS)["badsize"].format(MAX_SIDE))
    token = secrets.token_hex(nbytes=5)
    orgphoto = outphoto = None
    try:
        orgphoto = await event.reply_message.download_media(event.client.PATH + f"Resize-{token}")
        outphoto = event.client.PATH + f"Resized-{token}.png"
        await asyncio.to_thread(resize_image, orgphoto, outphoto, width, height)
        caption = client.getstrings(STRINGS)["resizephoto"].format(width, height)
        await event.client.send_file(event.chat_id, outphoto, force_document=True, caption=caption)
        await event.delete()
    finally:
        for path in (orgphoto, outphoto):
            if path and os.path.exists(path):
                os.remove(path)
