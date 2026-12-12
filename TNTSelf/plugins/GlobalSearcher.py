from telethon import functions,types
from TNTSelf import client

__NAME__="Global Search"
__INFO__={"Help":"Search Telegram messages across accessible chats with media filters.","Help_fa":"جستجوی پیام‌ها در گفتگوهای قابل دسترس با فیلتر رسانه.","Commands":{"{CMD}SG<Type> [Text]":{"Help":"Types: All, Photo, Video, Gif, Voice, Music, File, Url.","Help_fa":"نوع‌ها: All، Photo، Video، Gif، Voice، Music، File و Url.","Input":{"<Text>":"Optional search phrase"}}}}
client.HELP.update({__NAME__:__INFO__})
FILTERS={"All":None,"Photo":types.InputMessagesFilterPhotos,"Video":types.InputMessagesFilterVideo,"Gif":types.InputMessagesFilterGif,"Voice":types.InputMessagesFilterVoice,"Music":types.InputMessagesFilterMusic,"File":types.InputMessagesFilterDocument,"Url":types.InputMessagesFilterUrl}

@client.Command(command=r"SG(All|Photo|Video|Gif|Voice|Music|File|Url)\s*(.*)")
async def globalsearch(event):
    await event.edit(client.STRINGS["wait"])
    kind=event.pattern_match.group(1)
    query=(event.pattern_match.group(2) or "").strip()
    rows=[]
    try:
        async for msg in event.client.iter_messages(None,search=query or None,filter=FILTERS[kind],limit=50):
            chat=msg.chat
            if not chat: continue
            title=getattr(chat,"title",None) or getattr(chat,"first_name",None) or "Private chat"
            if getattr(chat,"username",None): link=f"https://t.me/{chat.username}/{msg.id}"
            elif getattr(chat,"broadcast",False) or getattr(chat,"megagroup",False):
                try:
                    exported=await event.client(functions.channels.ExportMessageLinkRequest(channel=chat,id=msg.id))
                    link=exported.link
                except Exception: link=None
            else: link=None
            label=f"[{title}]({link})" if link else title
            preview=(msg.message or "").replace("\n"," ")[:100]
            rows.append(f"{len(rows)+1}. {label} · `{msg.id}`"+(f"\n   {preview}" if preview else ""))
        if not rows:return await event.edit(f"نتیجه‌ای پیدا نشد.\nفیلتر: **{kind}**")
        await event.edit(f"🔎 **جستجوی سراسری تلگرام**\nفیلتر: **{kind}** · عبارت: `{query or '—'}`\n\n"+"\n".join(rows))
    except Exception as exc: await event.edit("جستجوی سراسری ناموفق بود: "+str(exc)[:180])
