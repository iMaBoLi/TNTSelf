from TNTSelf import client

LISTS={
"Save":("Saved","SAVED_LIST"),"Enemy":("Enemies","ENEMY_LIST"),"Timer":("Timers","TIMER_LIST"),
"Until":("Countdowns","UNTIL_LIST"),"White":("White list","WHITE_LIST"),"Black":("Black list","BLACK_LIST"),
"Name":("Names","NAME_LIST"),"Bio":("Bios","BIO_LIST"),"Photo":("Photos","PHOTO_LIST"),"Texttime":("Text time","TEXTTIME_LIST"),
"Echo":("Echo users","ECHO_USERS"),"Repeat":("Repeats","REPEAT_LIST"),"Love":("Loves","LOVE_LIST"),"Lovetime":("Love time","LOVETIME_LIST"),
"Auto":("Auto chats","AUTO_CHATS"),"Action":("Actions","ACTION_CHATS"),"Reaction":("Reactions","REACTION_CHATS"),
"Comment":("Comments","COMMENT_CHATS"),"Welcome":("Welcome","WELCOME_CHATS"),"Goodby":("Goodbye","GOODBY_CHATS"),
"Mutepv":("Muted users","MUTEPV_USERS"),"Filterpv":("Private filter","FILTERPV_WORDS")}
__NAME__="Saved Lists"
__INFO__={"Help":"Inspect saved configuration lists. Supports dictionaries and sequences safely.","Commands":{"{CMD}<Name> list":{"Help":"Show a saved list, e.g. White list or Goodby list."}}}
client.HELP.update({__NAME__:__INFO__})
_PATTERN="|".join(sorted(LISTS,key=len,reverse=True))

@client.Command(command=rf"({_PATTERN})\s+list")
async def getlists(event):
    await event.edit(client.STRINGS["wait"])
    name=event.pattern_match.group(1)
    label,key=LISTS[name]
    data=event.client.DB.get_key(key)
    if not data: return await event.edit(f"📭 **The {label} list is empty.**")
    items=list(data.items()) if isinstance(data,dict) else list(enumerate(data,1)) if isinstance(data,(list,tuple,set)) else [("Value",data)]
    lines=[f"📚 **{label}** · {len(items)} items",""]
    for i,(k,v) in enumerate(items[:100],1):
        value=str(v).replace("\n"," ")[:180]
        lines.append(f"{i}. `{str(k)[:80]}`"+(f" → {value}" if isinstance(data,dict) else ""))
    if len(items)>100: lines.append(f"… and {len(items)-100} more")
    await event.edit("\n".join(lines))
