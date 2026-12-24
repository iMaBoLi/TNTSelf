from datetime import datetime, timedelta, timezone
from TNTSelf import client

__NAME__="Get Joins"
__INFO__={"Help":"List Recent Join And Invite Actions From A Chat Admin Log.","Commands":{"{CMD}GetJoins":{"Help":"Get Up To 30 Recent Join Events.","Getid":"Run In A Group Or Provide A Chat ID/Username."}}}
client.HELP.update({__NAME__:__INFO__})

@client.Command(command="GetJoins",chatid=True)
async def getjoins(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid: return await event.edit(client.STRINGS["chat"]["all"])
    try:
        chat=await event.client.get_entity(event.chatid)
        if not await event.checkAdmin(chat=chat): return await event.edit("**֍ You Must Be An Admin Of This Chat To View Join Logs.**")
        cutoff=datetime.now(timezone.utc)-timedelta(days=7)
        rows=[]
        async for log in event.client.iter_admin_log(event.chatid,join=True,invite=True):
            if log.date and log.date.replace(tzinfo=timezone.utc)<cutoff: break
            try: user=await event.client.get_entity((log.user.id if getattr(log, "user", None) else getattr(getattr(log, "member", None), "user", None) and log.member.user.id))
            except Exception: continue
            age=client.functions.convert_time((datetime.now(timezone.utc)-log.date.replace(tzinfo=timezone.utc)).total_seconds()) if log.date else "?"
            rows.append(f"{len(rows)+1}. {client.functions.mention(user)} · `{user.id}` · {age} Ago")
            if len(rows)>=30: break
        title=f"**֍ RECENT JOINS · {getattr(chat,'title','Chat')}**"
        await event.edit("**֍ "+title+"**\n\n"+("\n".join(rows) if rows else "Nothing Recorded Recently."))
    except Exception as exc: await event.edit("**֍ Could Not Fetch The Log:** "+str(exc)[:180])
