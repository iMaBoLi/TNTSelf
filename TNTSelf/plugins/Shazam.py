from TNTSelf import client
import os
import aiohttp
import base64
import json

__INFO__ = {
    "Category": "Usage",
    "Name": "Shazam",
    "Info": {
        "Help": "To Recognize Your Musics In ACRCloud!",
        "Commands": {
            "{CMD}SShazam": {
                "Help": "To Search ACRCloud",
                "Reply": ["Music", "Video", "Voice"],
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "notfound": "**{STR} The Music Is Not Find In ACRCloud!**",
    "caption": "**{STR} The Music In ACRCloud!**\n\n**{STR} Title:** ( `{}` )\n**{STR} Artist:** ( `{}` )",
}

ACR_HOST = "identify-ap-southeast-1.acrcloud.com"
ACR_ACCESS_KEY = "56c403f738983eb4b9b37760004e6338"
ACR_ACCESS_SECRET = "mXI8eZ4EZTho4VHkLaPumT3iWFbfX9btICfUmZYh"

async def acrcloud_recognize(file_path):
    with open(file_path, 'rb') as f:
        sample = f.read(3 * 1024 * 1024)

    url = f"https://{ACR_HOST}/v1/identify"
    data_type = "audio"
    signature_version = "1"
    import time, hmac, hashlib

    timestamp = str(int(time.time()))
    string_to_sign = f"POST\n/v1/identify\n{ACR_ACCESS_KEY}\n{data_type}\n{signature_version}\n{timestamp}"
    sign = base64.b64encode(hmac.new(ACR_ACCESS_SECRET.encode(), string_to_sign.encode(), digestmod=hashlib.sha1).digest()).decode()

    payload = {
        "access_key": ACR_ACCESS_KEY,
        "data_type": data_type,
        "signature_version": signature_version,
        "signature": sign,
        "sample_bytes": len(sample),
        "timestamp": timestamp,
    }
    files = {
        'sample': sample,
        'params': json.dumps(payload),
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(url, data=files) as resp:
            if resp.status == 200:
                return await resp.json()
            return None

@client.Command(command="SShazam")
async def searchshazam(event):
    await event.edit(client.STRINGS["wait"])
    if not (reply := event.checkReply(["Music", "Video", "Voice"])):
        if event.reply_message.file.size > client.MAX_SIZE:
            return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
        callback = event.progress(download=True)
        file_path = await event.reply_message.download_media(event.client.PATH, progress_callback=callback)

        acr_result = await acrcloud_recognize(file_path)
        if acr_result and acr_result.get("status", {}).get("msg") == "Success":
            metadata = acr_result["metadata"]["music"][0]
            title = metadata.get("title", "Unknown")
            subtitle = metadata.get("artists", [{}])[0].get("name", "Unknown")
            thumb = metadata.get("album", {}).get("coverart", None)
            caption = client.getstrings(STRINGS)["caption"].format(title, subtitle)
            if thumb:
                await event.client.send_file(event.chat_id, thumb, caption=caption)
            else:
                await event.client.send_message(event.chat_id, caption)
        else:
            await event.edit(client.getstrings(STRINGS)["notfound"])

        os.remove(file_path)
        await event.delete()
    else:
        return await event.edit(reply)