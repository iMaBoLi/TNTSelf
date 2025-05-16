from TNTSelf import client
import secrets
import os

__INFO__ = {
    "Category": "Convert",
    "Name": "Flip Photo",
    "Info": {
        "Help": "To Filp Vertically|Horizontally Photos!",
        "Commands": {
            "{CMD}SVFlip": {
                "Help": "To Flip Vertically Photo",
                "Reply": ["Photo"]
            },
            "{CMD}SHFlip": {
                "Help": "To Flip Horizontally Photo",
                "Reply": ["Photo"]
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "flip": "**{STR} The Photo Was {} Flipped!**"
}

@client.Command(command="S(H|V)Flip")
async def flipphoto(event):
    
    await event.edit(client.STRINGS["wait"])
    
    if reply:= event.checkReply(["Photo"]):
        return await event.edit(reply)

    flipmode = event.pattern_match.group(1).upper()
    
    token = secrets.token_hex(nbytes=8)
    filename = event.client.PATH + f"Flip-{token}-{flipmode}.jpg"
    photo = await event.reply_message.download_media(filename)
    
    newphoto = event.client.PATH + f"Fliped-" + os.path.basename(photo)
    
    if flipmode == "H":
        CMD = f'ffmpeg -i {photo} -vf "hflip" {newphoto}'
        caption = client.getstrings(STRINGS)["flip"].format("Horizontally")
    elif flipmode == "V":
        CMD = f'ffmpeg -i {photo} -vf "vflip" {newphoto}'
        caption = client.getstrings(STRINGS)["flip"].format("Vertically")
    
    await client.functions.runcmd(CMD)
    
    await event.client.send_file(event.chat_id, newphoto, caption=caption)
    
    os.remove(photo)
    os.remove(newphoto)
    
    await event.delete()
