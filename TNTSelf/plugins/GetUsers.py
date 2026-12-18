from pyrogram import enums
from TNTSelf import client

__NAME__="Get Users"
__INFO__={"Help":"List administrators, recent members, bots, banned and kicked users.","Commands":{f"{{CMD}}Get{x}":{"Help":f"List {x.lower()} in a chat.","Getid":"Run in a group or provide a chat ID/username."} for x in ("Admins","Recents","Bots","Bans","Kicks")}}
client.HELP.update({__NAME__:__INFO__})
FILTERS={"Admins":enums.ChatMembersFilter.ADMINISTRATORS,"Recents":enums.ChatMembersFilter.RECENT,"Bots":enums.ChatMembersFilter.BOTS,"Bans":enums.ChatMembersFilter.RESTRICTED,"Kicks":enums.ChatMembersFilter.BANNED}

@client.Command(command=r"Get(Admins|Recents|Bots|Bans|Kicks)",chatid=True)
async def getusers(event):
    await event.edit(client.STRINGS["wait"])
    if not event.chatid: return await event.edit(client.STRINGS["chat"]["all"])
    kind=event.pattern_match.group(1)
    try:
        chat=await event.client.get_chat(event.chatid)
        isadmin=await event.checkAdmin(chat=chat)
        if kind in ("Bans","Kicks") and not isadmin: return await event.edit("Only chat admins can view this list.")
        flt=FILTERS[kind]
        rows=[]
        async for member in event.client.get_chat_members(chat.id,filter=flt,limit=100):
            user=member.user
            if not user: continue
            rank=""
            if kind=="Admins" and isadmin:
                rank=getattr(member,"custom_title",None) or ("Owner" if member.status==enums.ChatMemberStatus.OWNER else "Admin")
            rows.append(f"{len(rows)+1}. {client.functions.mention(user)} · `{user.id}`"+(f" · {rank}" if rank else ""))
        await event.edit(f"👥 **{kind} · {getattr(chat,'title','Chat')}** · {len(rows)}\n\n"+("\n".join(rows) if rows else "The list is empty."))
    except Exception as exc: await event.edit("Could not fetch the list: "+str(exc)[:200])
