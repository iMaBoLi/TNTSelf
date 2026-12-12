import os
from telethon import functions
from TNTSelf import client

__NAME__="Get Stories"
__INFO__={"Help":"Fetch accessible active or pinned stories for a user.","Help_fa":"دریافت استوری‌های فعال یا سنجاق‌شدهٔ قابل دسترس.","Commands":{"{CMD}GetStories":{"Help":"Fetch active stories.","Help_fa":"دریافت استوری‌های فعال.","Getid":"Reply to a user or provide user ID/username."},"{CMD}GetPinStories":{"Help":"Fetch pinned stories.","Help_fa":"دریافت استوری‌های سنجاق‌شده.","Getid":"Reply to a user or provide user ID/username."}}}
client.HELP.update({__NAME__:__INFO__})

async def _send_stories(event,peer,story_ids=None,pinned=False):
    files=[]
    try:
        if pinned:
            result=await event.client(functions.stories.GetPinnedStoriesRequest(peer=peer,offset_id=0,limit=100))
            ids=getattr(result,"pinned_to_top",[]) or []
            if not ids: return 0
            result=await event.client(functions.stories.GetStoriesByIDRequest(peer=peer,id=ids))
            stories=result.stories
        else:
            result=await event.client(functions.stories.GetPeerStoriesRequest(peer=peer))
            stories=getattr(getattr(result,"stories",None),"stories",[]) or []
        sent=0
        for story in stories[:30]:
            if not getattr(story,"media",None): continue
            path=await event.client.download_media(story.media,file=event.client.PATH)
            if not path: continue
            files.append(path)
            await event.client.send_file(event.chat_id,path,caption=f"📖 Story {sent+1}")
            sent+=1
        return sent
    finally:
        for path in files:
            if os.path.isfile(path):
                try: os.remove(path)
                except OSError: pass

@client.Command(command="GetStories",userid=True)
async def getstories(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid: return await event.edit(client.STRINGS["user"]["all"])
    try:
        user=await event.client.get_entity(event.userid)
        count=await _send_stories(event,event.userid)
        await event.edit(f"استوری قابل دریافت: **{count}**")
    except Exception as exc: await event.edit("دریافت استوری ناموفق بود: "+str(exc)[:200])

@client.Command(command="GetPinStories",userid=True)
async def getpinstories(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid: return await event.edit(client.STRINGS["user"]["all"])
    try:
        count=await _send_stories(event,event.userid,pinned=True)
        await event.edit(f"استوری سنجاق‌شدهٔ قابل دریافت: **{count}**")
    except Exception as exc: await event.edit("دریافت استوری‌های سنجاق‌شده ناموفق بود: "+str(exc)[:200])
