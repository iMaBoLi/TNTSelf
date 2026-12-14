import os
from TNTSelf import client

__NAME__="Get Stories"
__INFO__={"Help":"Fetch accessible active or pinned stories for a user.","Commands":{"{CMD}GetStories":{"Help":"Fetch active stories.","Getid":"Reply to a user or provide user ID/username."},"{CMD}GetPinStories":{"Help":"Fetch pinned stories.","Getid":"Reply to a user or provide user ID/username."}}}
client.HELP.update({__NAME__:__INFO__})

async def _send_stories(event,peer,story_ids=None,pinned=False):
    files=[]
    try:
        if pinned:
            stories=[s async for s in event.client.get_pinned_stories(peer,limit=100)]
        else:
            stories=[s async for s in event.client.get_chat_stories(peer)]
        sent=0
        for story in stories[:30]:
            if not (getattr(story,"photo",None) or getattr(story,"video",None)): continue
            path=await event.client.download_media(story,file=event.client.PATH)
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
        count=await _send_stories(event,event.userid)
        await event.edit(f"Available stories: **{count}**")
    except Exception as exc: await event.edit("Could not fetch stories: "+str(exc)[:200])

@client.Command(command="GetPinStories",userid=True)
async def getpinstories(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid: return await event.edit(client.STRINGS["user"]["all"])
    try:
        count=await _send_stories(event,event.userid,pinned=True)
        await event.edit(f"Available pinned stories: **{count}**")
    except Exception as exc: await event.edit("Could not fetch pinned stories: "+str(exc)[:200])
