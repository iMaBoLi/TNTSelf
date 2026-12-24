import os
from TNTSelf import client

__NAME__="Get Profiles"
__INFO__={"Help":"Retrieve Profile Photos And Profile Videos In Manageable Albums.","Commands":{"{CMD}GProfiles":{"Help":"Get Profile Media For A User.","Getid":"Reply To A User Or Provide A User ID/Username."}}}
client.HELP.update({__NAME__:__INFO__})

@client.Command(command="GProfiles",userid=True)
async def getprofiles(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid: return await event.edit(client.STRINGS["user"]["all"])
    paths=[]
    try:
        user=await event.client.get_entity(event.userid)
        photos=[p async for p in event.client.get_chat_photos(user.id,limit=60)]
        if not photos: return await event.edit(f"**֍ No Profile Media Found For {client.functions.mention(user)}.**")
        caption=f"**֍ PROFILE MEDIA · {client.functions.mention(user)}**"
        for photo in photos:
            path=await event.client.download_media(photo.file_id,file=event.client.PATH)
            if path: paths.append(path)
        for start in range(0,len(paths),9):
            await event.client.send_file(event.chat_id,paths[start:start+9],caption=caption if start==0 else None)
        await event.delete()
    except Exception as exc: await event.edit("**֍ Could Not Fetch The Profile:** "+str(exc)[:200])
    finally:
        for path in paths:
            if isinstance(path,str) and os.path.isfile(path):
                try: os.remove(path)
                except OSError: pass
