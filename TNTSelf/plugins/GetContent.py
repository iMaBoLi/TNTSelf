import re
from TNTSelf import client
from TNTSelf.theme import Raw

__NAME__="Get Content"
__INFO__={"Help":"Fetch A Telegram Post By Public Or Private Message Link, Including Media.","Commands":{"{CMD}GetContent <Link>":{"Help":"Fetch A Telegram Post.","Input":{"<Link>":"t.me/Channel/123 Or t.me/c/123/456"}}}}
client.HELP.update({__NAME__:__INFO__})

@client.Command(command=r"GetContent\s+(https?://\S+)")
async def getcontent(event):
    await event.edit(client.STRINGS["wait"])
    url=event.pattern_match.group(1).rstrip(").,]")
    m=re.search(r"(?:t\.me|telegram\.me)/(?:c/)?([^/?]+)/([0-9]+)",url)
    if not m: return await event.edit("**֍ Invalid Telegram Message Link.**")
    peer,msgid=m.group(1),int(m.group(2))
    if peer.isdigit(): peer=int("-100"+peer) if not str(peer).startswith("-100") else int(peer)
    try:
        msg=await event.client.get_messages(peer,ids=msgid)
        if not msg: return await event.edit("**֍ Message Not Found Or Not Accessible.**")
        try:
            await event.client.send_copy(event.chat_id,msg)
        except Exception:
            if not msg.media: raise
            if msg.file and msg.file.size and msg.file.size>client.MAX_SIZE:
                return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
            path=await msg.download_media(file=event.client.PATH,progress_callback=event.progress(download=True))
            try:
                await event.client.send_file(event.chat_id,path,caption=Raw((msg.message or "")[:1024]),supports_streaming=True,progress_callback=event.progress(upload=True))
            finally:
                import os
                if path and os.path.exists(path): os.remove(path)
        await event.delete()
    except Exception as exc:
        await event.edit("**֍ Could Not Fetch The Message:** "+str(exc)[:220])
