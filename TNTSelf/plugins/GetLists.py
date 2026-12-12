from TNTSelf import client

LISTS={
"Save":("ذخیره‌شده‌ها","SAVED_LIST"),"Enemy":("دشمن‌ها","ENEMY_LIST"),"Timer":("تایمرها","TIMER_LIST"),
"Until":("شمارش‌معکوس‌ها","UNTIL_LIST"),"White":("فهرست سفید","WHITE_LIST"),"Black":("فهرست سیاه","BLACK_LIST"),
"Name":("نام‌ها","NAME_LIST"),"Bio":("بیوها","BIO_LIST"),"Photo":("تصاویر","PHOTO_LIST"),"Texttime":("زمان‌بندی متن","TEXTTIME_LIST"),
"Echo":("کاربران اکو","ECHO_USERS"),"Repeat":("تکرارها","REPEAT_LIST"),"Love":("علاقه‌ها","LOVE_LIST"),"Lovetime":("زمان علاقه","LOVETIME_LIST"),
"Auto":("گفتگوهای خودکار","AUTO_CHATS"),"Action":("اکشن‌ها","ACTION_CHATS"),"Reaction":("واکنش‌ها","REACTION_CHATS"),
"Comment":("کامنت‌ها","COMMENT_CHATS"),"Welcome":("خوشامدگویی","WELCOME_CHATS"),"Goodby":("خداحافظی","GOODBY_CHATS"),
"Mutepv":("کاربران بی‌صدا","MUTEPV_USERS"),"Filterpv":("فیلتر خصوصی","FILTERPV_WORDS")}
__NAME__="Saved Lists"
__INFO__={"Help":"Inspect saved configuration lists. Supports dictionaries and sequences safely.","Help_fa":"مشاهده فهرست‌های ذخیره‌شده و مقادیر آن‌ها.","Commands":{"{CMD}<Name> list":{"Help":"Show a saved list, e.g. White list or Goodby list.","Help_fa":"نمایش یک فهرست ذخیره‌شده؛ مانند White list."}}}
client.HELP.update({__NAME__:__INFO__})
_PATTERN="|".join(sorted(LISTS,key=len,reverse=True))

@client.Command(command=rf"({_PATTERN})\s+list")
async def getlists(event):
    await event.edit(client.STRINGS["wait"])
    name=event.pattern_match.group(1)
    label,key=LISTS[name]
    data=event.client.DB.get_key(key)
    if not data: return await event.edit(f"📭 **فهرست {label} خالی است.**")
    items=list(data.items()) if isinstance(data,dict) else list(enumerate(data,1)) if isinstance(data,(list,tuple,set)) else [("Value",data)]
    lines=[f"📚 **{label}** · {len(items)} مورد",""]
    for i,(k,v) in enumerate(items[:100],1):
        value=str(v).replace("\n"," ")[:180]
        lines.append(f"{i}. `{str(k)[:80]}`"+(f" → {value}" if isinstance(data,dict) else ""))
    if len(items)>100: lines.append(f"… و {len(items)-100} مورد دیگر")
    await event.edit("\n".join(lines))
