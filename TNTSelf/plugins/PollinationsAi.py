from TNTSelf import client
import requests
import urllib.parse
import os

__INFO__ = {
    "Category": "Tools",
    "Name": "Pollinations",
    "Info": {
        "Help": "To Craete Images With Pollinations Ai For Prompts!",
        "Commands": {
            "{CMD}GenPoll <Prompt>": {
                "Help": "To Generate Photo",
                "Input": {
                    "<Prompt>": "Your Prompt For Generate Photo",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "image_done": "**{STR} The Pollinations Ai Image Successfuly Created!**",
    "image_error": "**{STR} The Image Is Not Created!**\n\n**{STR} Error:** ( `{}` )",
}

@client.Command(command=r"GenPoll ([\s\S]*)")
async def genimagepoll(event):
    await event.edit(client.STRINGS["wait"])
    prompt = event.pattern_match.group(1)
    try:
        encoded_prompt = urllib.parse.quote(prompt)
        image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}"
        imgpath = os.path.join(event.client.PATH, f"ImagePoll-{prompt[:5]}.png")
        imgfile = await client.functions.download_file(image_url, imgpath)
        caption = client.getstrings(STRINGS)["image_done"]
        await event.client.send_file(event.chat_id, imgfile, caption=caption, force_document=True)
        await event.delete()
        os.remove(imgfile)
    except Exception as error:
        await event.edit(client.getstrings(STRINGS)["image_error"].format(str(error)))