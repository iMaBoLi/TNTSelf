from datetime import datetime, timedelta, timezone
from TNTSelf import client

__NAME__="Get Lefts"
__INFO__={"Help":"List recent leave and kick actions from a chat admin log.","Commands":{"{CMD}GetLefts":{"Help":"Get up to 30 recent leave events.","Getid":"Run in a group or provide a chat ID/username."}}}
client.HELP.update({__NAME__:__INFO__})

@client.Command(command="GetLefts",chatid=True)
async def getlefts(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid: return await event.edit(client.STRINGS["chat"]["all"])
    try:
        chat=await event.client.get_entity(event.chatid)
        if not await event.checkAdmin(chat=chat): return await event.edit("You must be an admin of this chat to view leave logs.")
        cutoff=datetime.now(timezone.utc)-timedelta(days=7)
        rows=[]
        async for log in event.client.iter_admin_log(event.chatid,leave=True):
            if log.date and log.date.replace(tzinfo=timezone.utc)<cutoff: break
            try: user=await event.client.get_entity((log.user.id if getattr(log, "user", None) else getattr(getattr(log, "member", None), "user", None) and log.member.user.id))
            except Exception: continue
            age=client.functions.convert_time((datetime.now(timezone.utc)-log.date.replace(tzinfo=timezone.utc)).total_seconds()) if log.date else "?"
            rows.append(f"{len(rows)+1}. {client.functions.mention(user)} · `{user.id}` · {age} ago")
            if len(rows)>=30: break
        await event.edit(f"🚪 **RECENT LEAVES · {getattr(chat,'title','Chat')}**\n\n"+("\n".join(rows) if rows else "Nothing recorded recently."))
    except Exception as exc: await event.edit("Could not fetch the log: "+str(exc)[:180])
