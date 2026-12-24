from TNTSelf import client

LISTS={
"Save":("Saved","SAVED_LIST"),"Enemy":("Enemies","ENEMY_LIST"),"Timer":("Timers","TIMER_LIST"),
"Until":("Countdowns","UNTIL_LIST"),"White":("White List","WHITE_LIST"),"Black":("Black List","BLACK_LIST"),
"Name":("Names","NAME_LIST"),"Bio":("Bios","BIO_LIST"),"Photo":("Photos","PHOTO_LIST"),"Texttime":("Text Time","TEXTTIME_LIST"),
"Echo":("Echo Users","ECHO_USERS"),"Repeat":("Repeats","REPEAT_LIST"),"Love":("Loves","LOVE_LIST"),"Lovetime":("Love Time","LOVETIME_LIST"),
"Auto":("Auto Chats","AUTO_CHATS"),"Action":("Actions","ACTION_CHATS"),"Reaction":("Reactions","REACTION_CHATS"),
"Comment":("Comments","COMMENT_CHATS"),"Welcome":("Welcome","WELCOME_CHATS"),"Goodby":("Goodbye","GOODBY_CHATS"),
"Mutepv":("Muted Users","MUTEPV_USERS"),"Filterpv":("Private Filter","FILTERPV_WORDS")}
__NAME__="Saved Lists"
__INFO__={"Help":"Inspect Saved Configuration Lists. Supports Dictionaries And Sequences Safely.","Commands":{"{CMD}<Name> list":{"Help":"Show A Saved List, e.g. White List Or Goodby List."}}}
client.HELP.update({__NAME__:__INFO__})
_PATTERN="|".join(sorted(LISTS,key=len,reverse=True))

@client.Command(command=rf"({_PATTERN})\s+list")
async def getlists(event):
    await event.edit(client.STRINGS["wait"])
    name=event.pattern_match.group(1)
    label,key=LISTS[name]
    data=event.client.DB.get_key(key)
    if not data: return await event.edit(f"**֍ The {label} List Is Empty.**")
    items=list(data.items()) if isinstance(data,dict) else list(enumerate(data,1)) if isinstance(data,(list,tuple,set)) else [("Value",data)]
    lines=[f"**֍ {label}** · {len(items)} Items",""]
    for i,(k,v) in enumerate(items[:100],1):
        value=str(v).replace("\n"," ")[:180]
        lines.append(f"{i}. `{str(k)[:80]}`"+(f" → {value}" if isinstance(data,dict) else ""))
    if len(items)>100: lines.append(f"… And {len(items)-100} More")
    await event.edit("\n".join(lines))
