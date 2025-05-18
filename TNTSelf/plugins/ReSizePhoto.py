from TNTSelf import client
from PIL import Image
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
client.HELP.update({__NAME__: __INFO__})                "Help": "To ReSize Photo",
                "Input": {
                    "<Width>": "Width Size",
                    "<Height>": "Height Size",
                },
                "Reply": ["Photo"]
            },
        },
    },
}

STRINGS = {
    "resizephoto": "**{STR} The Photo Has Been Resized Successfully!**\n\n**{STR} Width:** ( `{}` )\n**{STR} Height:** ( `{}` )",
}

def resize_image(input_path, output_path, new_width, new_height):
    img = Image.open(input_path).convert("RGB")
    original_width, original_height = img.size
    aspect_ratio = min(new_width/original_width, new_height/original_height)
    final_width = int(original_width * aspect_ratio)
    final_height = int(original_height * aspect_ratio)
    resized_img = img.resize((final_width, final_height), Image.LANCZOS)
    new_img = Image.new("RGB", (new_width, new_height), (255, 255, 255))
    offset = ((new_width - final_width) // 2, (new_height - final_height) // 2)
    new_img.paste(resized_img, offset)
    new_img.save(output_path, format="PNG")

@client.Command(command=r"SSize (\d*)\-(\d*)")
async def resizephoto(event):
    await event.edit(client.STRINGS["wait"])
    if reply:= event.checkReply(["Photo"]):
        return await event.edit(reply)
    width = int(event.pattern_match.group(1))
    height = int(event.pattern_match.group(2))
    token = secrets.token_hex(nbytes=5)
    pdown = event.client.PATH + f"Resize-{token}"
    orgphoto = await event.reply_message.download_media(pdown)
    outphoto = event.client.PATH + f"Resized-{token}.png"
    resize_image(orgphoto, outphoto, width, height)
    caption = client.getstrings(STRINGS)["resizephoto"].format(width, height)
    await event.client.send_file(event.chat_id, outphoto, force_document=True, caption=caption)
    os.remove(orgphoto)
    os.remove(outphoto)
    await event.delete()