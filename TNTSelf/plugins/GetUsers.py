from telethon import types
from TNTSelf import client

__NAME__="Get Users"
__INFO__={"Help":"List administrators, recent members, bots, banned and kicked users.","Help_fa":"فهرست مدیران، اعضای اخیر، ربات‌ها، مسدودها و اخراج‌شده‌ها.","Commands":{f"{{CMD}}Get{x}":{"Help":f"List {x.lower()} in a chat.","Help_fa":"نمایش فهرست کاربران گفتگو.","Getid":"Run in a group or provide a chat ID/username."} for x in ("Admins","Recents","Bots","Bans","Kicks")}}
client.HELP.update({__NAME__:__INFO__})
FILTERS={"Admins":types.ChannelParticipantsAdmins,"Recents":types.ChannelParticipantsRecent,"Bots":types.ChannelParticipantsBots,"Bans":types.ChannelParticipantsKicked,"Kicks":types.ChannelParticipantsKicked}

@client.Command(command=r"Get(Admins|Recents|Bots|Bans|Kicks)",chatid=True)
async def getusers(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid: return await event.edit(client.STRINGS["chat"]["all"])
    kind=event.pattern_match.group(1)
    try:
        chat=await event.client.get_entity(event.chatid)
        isadmin=event.checkAdmin(chat=chat)
        if kind in ("Bans","Kicks") and not isadmin: return await event.edit("فقط مدیران گفتگو می‌توانند این فهرست را ببینند.")
        flt=types.ChannelParticipantsBanned if kind=="Bans" else FILTERS[kind]
        rows=[]
        async for user in event.client.iter_participants(chat,filter=flt,limit=100):
            rank=""
            if kind=="Admins" and isadmin:
                try:
                    perm=await event.client.get_permissions(chat,user)
                    rank=getattr(getattr(perm,"participant",None),"rank",None) or ("Owner" if perm.is_creator else "Admin")
                except Exception: rank="Admin"
            rows.append(f"{len(rows)+1}. {client.functions.mention(user)} · `{user.id}`"+(f" · {rank}" if rank else ""))
        await event.edit(f"👥 **{kind} · {getattr(chat,'title','Chat')}** · {len(rows)}\n\n"+("\n".join(rows) if rows else "فهرست خالی است."))
    except Exception as exc: await event.edit("دریافت فهرست ناموفق بود: "+str(exc)[:200])
