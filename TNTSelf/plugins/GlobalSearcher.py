from pyrogram import enums
from TNTSelf import client
from TNTSelf.functions.strings import themed

__NAME__="Global Search"
__INFO__={"Help":"Search Telegram Messages Across Accessible Chats With Media Filters.","Commands":{"{CMD}SG<Type> [Text]":{"Help":"Types: All, Photo, Video, Gif, Voice, Music, File, Url.","Input":{"<Text>":"Optional Search Phrase"}}}}
client.HELP.update({__NAME__:__INFO__})
F=enums.MessagesFilter
FILTERS={"All":F.EMPTY,"Photo":F.PHOTO,"Video":F.VIDEO,"Gif":F.ANIMATION,"Voice":F.VOICE_NOTE,"Music":F.AUDIO,"File":F.DOCUMENT,"Url":F.URL}

@client.Command(command=r"SG(All|Photo|Video|Gif|Voice|Music|File|Url)\s*(.*)")
async def globalsearch(event):
    await event.edit(client.STRINGS["wait"])
    kind=event.pattern_match.group(1)
    query=(event.pattern_match.group(2) or "").strip()
    rows=[]
    try:
        async for msg in event.client.search_global(query,filter=FILTERS[kind],limit=50):
            chat=msg.chat
            if not chat: continue
            title=getattr(chat,"title",None) or getattr(chat,"first_name",None) or "Private Chat"
            try: link=msg.link
            except Exception: link=None
            label=f"[{title}]({link})" if link else title
            preview=(msg.text or msg.caption or "").replace("\n"," ")[:100]
            rows.append(f"{len(rows)+1}. {label} · `{msg.id}`"+(f"\n   {preview}" if preview else ""))
        if not rows:return await event.edit(themed(f"No Results Found.\nFilter: **{kind}**"))
        await event.edit(f"🔎 **TELEGRAM GLOBAL SEARCH**\nFilter: **{kind}** · Query: `{query or '—'}`\n\n"+"\n".join(rows))
    except Exception as exc: await event.edit("**֍ Global Search Failed:** "+str(exc)[:180])
