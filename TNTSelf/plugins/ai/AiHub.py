"""General commands of the AI plugins: guide of all services and the shared history."""
import html
import os
import tempfile
import time

from TNTSelf import client
from TNTSelf.functions import aihub

__NAME__ = "AI Hub"
client.HELP.update({__NAME__: {
    "Help": "All AI Services And The Shared Conversation History.",
    "Commands": {
        "{CMD}AiHelp": {"Help": "Complete Guide And List Of The AI Services (Persian)."},
        "{CMD}AiNew": {"Help": "Start A New Conversation."},
        "{CMD}AiChats": {"Help": "List Saved Conversations."},
        "{CMD}AiOpen <Number>": {"Help": "Continue A Saved Conversation In This Or Any Chat."},
        "{CMD}AiDel <Number>": {"Help": "Delete A Saved Conversation."},
        "{CMD}AiExport": {"Help": "Send The Current Conversation As An HTML File."},
    },
}})


@client.Command(command="AiHelp")
async def ai_help(event):
    free, keyed = [], []
    for service in aihub.SERVICES.values():
        row = f".{service.cmd}Help  {service.name}"
        if service.key_url:
            saved = "Key Saved" if event.client.DB.get_key(service.key_db) else "No Key"
            keyed.append(f"{row} ({saved})")
        else:
            free.append(row)
    lines = ["AI Services Guide", "Every Service Shows Its Full Guide With Its Own Help Command.", "",
             "Without Key:", *free, "", "With Free Key:", *keyed, "",
             "Shared History:", "Messages Are Saved In The Database And Can Be Continued From Any Chat With Any Service.",
             ".AiNew  New Chat", ".AiChats  Chat List", ".AiOpen 3  Continue Chat 3",
             ".AiDel 3  Delete Chat 3", ".AiExport  Get The Current Chat File", "",
             "Example:", ".OVH What Is The Capital Of Japan?", "Then In Another Chat:  .Kilo What Is Its Population?"]
    await aihub.show(event, "\n".join(lines))


@client.Command(command="AiNew")
async def ai_new(event):
    aihub.new_chat(event.client.DB)
    await aihub.show(event, "A New Chat Was Started. Previous Chats Are In .AiChats.")


@client.Command(command="AiChats")
async def ai_chats(event):
    db = event.client.DB
    current = aihub.current_chat(db)
    rows = [f"{'> ' if chat['id'] == current else ''}{chat['id']}. {' '.join(chat['title'].split())}  "
            f"({len(aihub.history(db, chat['id']))} Messages)" for chat in reversed(aihub.chats(db))]
    if not rows:
        return await aihub.show(event, "No Chat Has Been Saved Yet.")
    await aihub.show(event, "Chats:\n\n" + "\n".join(rows) + "\n\nContinue: .AiOpen Number")


@client.Command(command=r"AiOpen\s+(\d+)")
async def ai_open(event):
    db, cid = event.client.DB, int(event.pattern_match.group(1))
    if not any(chat["id"] == cid for chat in aihub.chats(db)):
        return await aihub.show(event, "This Chat Was Not Found. List: .AiChats")
    db.set_key("AI_CHAT", cid)
    last = aihub.history(db, cid)[-2:]
    preview = "\n\n".join(("You: " if row["role"] == "user" else "Answer: ") + row["text"][:500] for row in last)
    await aihub.show(event, f"Chat {cid} Was Opened.\n\n{preview}")


@client.Command(command=r"AiDel\s+(\d+)")
async def ai_delete(event):
    db, cid = event.client.DB, int(event.pattern_match.group(1))
    rows = aihub.chats(db)
    if not any(chat["id"] == cid for chat in rows):
        return await aihub.show(event, "This Chat Was Not Found. List: .AiChats")
    if aihub.current_chat(db) == cid:
        aihub.new_chat(db)
    db.set_key("AI_CHATS", [chat for chat in rows if chat["id"] != cid])
    db.del_key(f"AI_LOG_{cid}")
    await aihub.show(event, f"Chat {cid} Was Deleted.")


async def export_chat(event):
    db = event.client.DB
    rows = aihub.history(db, aihub.current_chat(db))
    if not rows:
        return await aihub.show(event, "The Current Chat Is Empty. List: .AiChats")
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
        await event.client.send_file(event.chat_id, path, caption="**֍ Chat History**")
    await event.delete()


@client.Command(command="AiExport")
async def ai_export(event):
    await export_chat(event)
