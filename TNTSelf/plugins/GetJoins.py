from datetime import datetime, timedelta, timezone
from TNTSelf import client

__NAME__="Get Joins"
__INFO__={"Help":"List recent join and invite actions from a chat admin log.","Help_fa":"نمایش ورودهای اخیر از گزارش مدیریتی گروه.","Commands":{"{CMD}GetJoins":{"Help":"Get up to 30 recent join events.","Help_fa":"نمایش حداکثر ۳۰ ورود اخیر.","Getid":"Run in a group or provide a chat ID/username."}}}
client.HELP.update({__NAME__:__INFO__})

@client.Command(command="GetJoins",chatid=True)
async def getjoins(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid: return await event.edit(client.STRINGS["chat"]["all"])
    try:
        chat=await event.client.get_entity(event.chatid)
        if not event.checkAdmin(chat=chat): return await event.edit("برای مشاهده گزارش ورودها باید مدیر این گفتگو باشی.")
        cutoff=datetime.now(timezone.utc)-timedelta(days=7)
        rows=[]
        async for log in event.client.iter_admin_log(event.chatid,join=True,invite=True):
            if log.date and log.date.replace(tzinfo=timezone.utc)<cutoff: break
            try: user=await event.client.get_entity(log.user_id)
            except Exception: continue
            age=client.functions.convert_time((datetime.now(timezone.utc)-log.date.replace(tzinfo=timezone.utc)).total_seconds()) if log.date else "?"
            rows.append(f"{len(rows)+1}. {client.functions.mention(user)} · `{user.id}` · {age} قبل")
            if len(rows)>=30: break
        title=f"👥 **ورودهای اخیر · {getattr(chat,'title','Chat')}**"
        await event.edit(title+"\n\n"+("\n".join(rows) if rows else "در بازهٔ اخیر موردی ثبت نشده است."))
    except Exception as exc: await event.edit("خطا در دریافت گزارش: "+str(exc)[:180])
