from datetime import datetime, timedelta, timezone
from TNTSelf import client

__NAME__="Get Lefts"
__INFO__={"Help":"List recent leave and kick actions from a chat admin log.","Help_fa":"نمایش خروج‌ها و اخراج‌های اخیر از گزارش مدیریتی.","Commands":{"{CMD}GetLefts":{"Help":"Get up to 30 recent leave events.","Help_fa":"نمایش حداکثر ۳۰ خروج اخیر.","Getid":"Run in a group or provide a chat ID/username."}}}
client.HELP.update({__NAME__:__INFO__})

@client.Command(command="GetLefts",chatid=True)
async def getlefts(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid: return await event.edit(client.STRINGS["chat"]["all"])
    try:
        chat=await event.client.get_entity(event.chatid)
        if not event.checkAdmin(chat=chat): return await event.edit("برای مشاهده گزارش خروج‌ها باید مدیر این گفتگو باشی.")
        cutoff=datetime.now(timezone.utc)-timedelta(days=7)
        rows=[]
        async for log in event.client.iter_admin_log(event.chatid,leave=True):
            if log.date and log.date.replace(tzinfo=timezone.utc)<cutoff: break
            try: user=await event.client.get_entity(log.user_id)
            except Exception: continue
            age=client.functions.convert_time((datetime.now(timezone.utc)-log.date.replace(tzinfo=timezone.utc)).total_seconds()) if log.date else "?"
            rows.append(f"{len(rows)+1}. {client.functions.mention(user)} · `{user.id}` · {age} قبل")
            if len(rows)>=30: break
        await event.edit(f"🚪 **خروج‌های اخیر · {getattr(chat,'title','Chat')}**\n\n"+("\n".join(rows) if rows else "در بازهٔ اخیر موردی ثبت نشده است."))
    except Exception as exc: await event.edit("خطا در دریافت گزارش: "+str(exc)[:180])
