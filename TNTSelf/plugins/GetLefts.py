from datetime import datetime, timedelta, timezone
from TNTSelf import client

__NAME__="Get Lefts"
__INFO__={"Help":"List Recent Leave And Kick Actions From A Chat Admin Log.","Commands":{"{CMD}GetLefts":{"Help":"Get Up To 30 Recent Leave Events.","Getid":"Run In A Group Or Provide A Chat ID/Username."}}}
client.HELP.update({__NAME__:__INFO__})

@client.Command(command="GetLefts",chatid=True)
async def getlefts(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid: return await event.edit(client.STRINGS["chat"]["all"])
    try:
        chat=await event.client.get_entity(event.chatid)
        if not await event.checkAdmin(chat=chat): return await event.edit("**֍ You Must Be An Admin Of This Chat To View Leave Logs.**")
        cutoff=datetime.now(timezone.utc)-timedelta(days=7)
        rows=[]
        async for log in event.client.iter_admin_log(event.chatid,leave=True):
            if log.date and log.date.replace(tzinfo=timezone.utc)<cutoff: break
            try: user=await event.client.get_entity((log.user.id if getattr(log, "user", None) else getattr(getattr(log, "member", None), "user", None) and log.member.user.id))
            except Exception: continue
            age=client.functions.convert_time((datetime.now(timezone.utc)-log.date.replace(tzinfo=timezone.utc)).total_seconds()) if log.date else "?"
            rows.append(f"{len(rows)+1}. {client.functions.mention(user)} · `{user.id}` · {age} ago")
            if len(rows)>=30: break
        await event.edit(f"🚪 **RECENT LEAVES · {getattr(chat,'title','Chat')}**\n\n"+("\n".join(rows) if rows else "Nothing Recorded Recently."))
    except Exception as exc: await event.edit("**֍ Could Not Fetch The Log:** "+str(exc)[:180])
