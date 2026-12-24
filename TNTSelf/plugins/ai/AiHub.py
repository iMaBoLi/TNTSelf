"""General commands of the AI plugins: guide of all services and the shared history."""
import html
import os
import tempfile
import time

from TNTSelf import client
from TNTSelf.functions import aihub

__NAME__ = "AI Hub"
client.HELP.update({__NAME__: {
    "Help": "To Use All AI Services With A Shared Conversation History.",
    "Commands": {
        "{CMD}AiHelp": {"Help": "To Show The Guide And The List Of AI Services."},
        "{CMD}AiNew": {"Help": "To Start A New Conversation."},
        "{CMD}AiChats": {"Help": "To List Saved Conversations."},
        "{CMD}AiOpen <Number>": {"Help": "To Continue A Saved Conversation In This Or Any Chat."},
        "{CMD}AiDel <Number>": {"Help": "To Delete A Saved Conversation."},
        "{CMD}AiExport": {"Help": "To Send The Current Conversation As An HTML File."},
    },
}})


@client.Command(command="AiHelp")
async def ai_help(event):
    free, keyed = [], []
    for service in aihub.SERVICES.values():
        row = f"• {client.CMD}{service.cmd}Help  {service.name}"
        if service.key_url:
            keyed.append(f"{row}  {'✅' if event.client.DB.get_key(service.key_db) else '❌'}")
        else:
            free.append(row)
    cmd = client.CMD
    lines = ["AI Services Guide", "", "Every Service Shows Its Full Guide With Its Own Help Command.", "",
             "֍ Without Key:", *free, "", "֍ With Free Key: ( ✅ Saved  ❌ Not Saved )", *keyed, "",
             "֍ Shared History:", "Messages Are Saved And Can Be Continued From Any Chat With Any Service.",
             f"• {cmd}AiNew  ( New Chat )", f"• {cmd}AiChats  ( Chat List )", f"• {cmd}AiOpen 3  ( Continue Chat 3 )",
             f"• {cmd}AiDel 3  ( Delete Chat 3 )", f"• {cmd}AiExport  ( Get The Current Chat File )", "",
             "֍ Example:", f"{cmd}OVH What Is The Capital Of Japan?",
             f"Then In Another Chat: {cmd}Kilo What Is Its Population?"]
    await aihub.show(event, "\n".join(lines))


@client.Command(command="AiNew")
async def ai_new(event):
    aihub.new_chat(event.client.DB)
    await aihub.show(event, f"A New Chat Has Been Started.\n\n֍ Previous Chats: {client.CMD}AiChats")


@client.Command(command="AiChats")
async def ai_chats(event):
    db = event.client.DB
    current = aihub.current_chat(db)
    rows = [f"{'֍' if chat['id'] == current else '•'} {chat['id']}. {' '.join(chat['title'].split())}  "
            f"( {len(aihub.history(db, chat['id']))} Messages )" for chat in reversed(aihub.chats(db))]
    if not rows:
        return await aihub.show(event, "No Chat Has Been Saved Yet.")
    await aihub.show(event, "Saved Chats\n\n" + "\n".join(rows) + f"\n\n֍ Continue: {client.CMD}AiOpen <Number>")


@client.Command(command=r"AiOpen\s+(\d+)")
async def ai_open(event):
    db, cid = event.client.DB, int(event.pattern_match.group(1))
    if not any(chat["id"] == cid for chat in aihub.chats(db)):
        return await aihub.show(event, f"This Chat Was Not Found.\n\n֍ Chat List: {client.CMD}AiChats")
    db.set_key("AI_CHAT", cid)
    last = aihub.history(db, cid)[-2:]
    preview = "\n\n".join(("֍ You: " if row["role"] == "user" else "֍ Answer: ") + row["text"][:500] for row in last)
    await aihub.show(event, f"Chat {cid} Has Been Opened.\n\n{preview}")


@client.Command(command=r"AiDel\s+(\d+)")
async def ai_delete(event):
    db, cid = event.client.DB, int(event.pattern_match.group(1))
    rows = aihub.chats(db)
    if not any(chat["id"] == cid for chat in rows):
        return await aihub.show(event, f"This Chat Was Not Found.\n\n֍ Chat List: {client.CMD}AiChats")
    if aihub.current_chat(db) == cid:
        aihub.new_chat(db)
    db.set_key("AI_CHATS", [chat for chat in rows if chat["id"] != cid])
    db.del_key(f"AI_LOG_{cid}")
    await aihub.show(event, f"Chat {cid} Has Been Deleted.")


async def export_chat(event):
    db = event.client.DB
    rows = aihub.history(db, aihub.current_chat(db))
    if not rows:
        return await aihub.show(event, f"The Current Chat Is Empty.\n\n֍ Chat List: {client.CMD}AiChats")
    articles = "".join(
        f'<article class="{row["role"]}"><b>{html.escape(row.get("by") or "You")}</b> '
        f'<small>{time.strftime("%Y-%m-%d %H:%M", time.localtime(row["ts"]))}</small>'
        f'<p dir="auto">{html.escape(row["text"])}</p></article>' for row in rows)
    page = ('<!doctype html><html lang="fa"><meta charset="utf-8"><title>AI Chat</title>'
            '<style>body{background:#111827;color:#eee;font:16px sans-serif;max-width:850px;margin:40px auto;'
            'padding:0 16px}article{padding:16px;margin:12px 0;border-radius:14px;background:#263244}'
            'article.user{background:#174b43}p{white-space:pre-wrap;overflow-wrap:anywhere}</style>'
            + articles + '</html>')
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "AI-Chat.html")
        with open(path, "w", encoding="utf-8") as stream:
            stream.write(page)
        await event.client.send_file(event.chat_id, path, caption="**֍ AI Chat History**")
    await event.delete()


@client.Command(command="AiExport")
async def ai_export(event):
    await export_chat(event)
