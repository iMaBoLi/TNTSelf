import os
from TNTSelf import client

__NAME__="Get Profiles"
__INFO__={"Help":"Retrieve profile photos and profile videos in manageable albums.","Help_fa":"دریافت تصاویر و ویدئوهای پروفایل در آلبوم‌های مرتب.","Commands":{"{CMD}GProfiles":{"Help":"Get profile media for a user.","Help_fa":"دریافت رسانه‌های پروفایل کاربر.","Getid":"Reply to a user or provide a user ID/username."}}}
client.HELP.update({__NAME__:__INFO__})

@client.Command(command="GProfiles",userid=True)
async def getprofiles(event):
    await event.edit(client.STRINGS["wait"])
    if not event.userid: return await event.edit(client.STRINGS["user"]["all"])
    paths=[]
    try:
        user=await event.client.get_entity(event.userid)
        photos=await event.client.get_profile_photos(user,limit=60)
        if not photos: return await event.edit(f"برای {client.functions.mention(user)} تصویری پیدا نشد.")
        caption=f"🖼 **رسانه‌های پروفایل {client.functions.mention(user)}**"
        for photo in photos:
            if getattr(photo,"video_sizes",None):
                path=await event.client.download_media(photo,file=event.client.PATH)
                if path: paths.append(path)
            else: paths.append(photo)
        for start in range(0,len(paths),9):
            await event.client.send_file(event.chat_id,paths[start:start+9],caption=caption if start==0 else None)
        await event.delete()
    except Exception as exc: await event.edit("دریافت پروفایل ناموفق بود: "+str(exc)[:200])
    finally:
        for path in paths:
            if isinstance(path,str) and os.path.isfile(path):
                try: os.remove(path)
                except OSError: pass
