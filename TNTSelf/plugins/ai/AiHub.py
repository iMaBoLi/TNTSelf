"""General commands of the AI plugins: guide of all services and the shared history."""
import html
import os
import tempfile
import time

from TNTSelf import client
from TNTSelf.functions import aihub

__NAME__ = "AI Hub"
client.HELP.update({__NAME__: {
    "Help": "All AI services and the shared conversation history.",
    "Commands": {
        "{CMD}AiHelp": {"Help": "Complete guide and list of the AI services (Persian)."},
        "{CMD}AiNew": {"Help": "Start a new conversation."},
        "{CMD}AiChats": {"Help": "List saved conversations."},
        "{CMD}AiOpen <Number>": {"Help": "Continue a saved conversation in this or any chat."},
        "{CMD}AiDel <Number>": {"Help": "Delete a saved conversation."},
        "{CMD}AiExport": {"Help": "Send the current conversation as an HTML file."},
    },
}})


@client.Command(command="AiHelp")
async def ai_help(event):
    free, keyed = [], []
    for service in aihub.SERVICES.values():
        row = f".{service.cmd}Help  {service.name}"
        if service.key_url:
            saved = "کلید ثبت شده" if event.client.DB.get_key(service.key_db) else "کلید ندارد"
            keyed.append(f"{row} ({saved})")
        else:
            free.append(row)
    lines = ["راهنمای هوش مصنوعی‌ها", "راهنمای کامل هر سرویس با دستور Help خودش می‌آید.", "",
             "بدون کلید:", *free, "", "با کلید رایگان:", *keyed, "",
             "تاریخچه مشترک:", "پیام‌ها در دیتابیس ذخیره می‌شوند و از هر چت و با هر سرویس ادامه پیدا می‌کنند.",
             ".AiNew  گفتگوی جدید", ".AiChats  لیست گفتگوها", ".AiOpen 3  ادامه گفتگوی ۳",
             ".AiDel 3  حذف گفتگوی ۳", ".AiExport  دریافت فایل گفتگوی فعلی", "",
             "مثال:", ".OVH پایتخت ژاپن کجاست؟", "بعد در چت دیگر:  .Kilo جمعیتش چقدر است؟"]
    await aihub.show(event, "\n".join(lines))


@client.Command(command="AiNew")
async def ai_new(event):
    aihub.new_chat(event.client.DB)
    await aihub.show(event, "گفتگوی جدید شروع شد. گفتگوهای قبلی در .AiChats هستند.")


@client.Command(command="AiChats")
async def ai_chats(event):
    db = event.client.DB
    current = aihub.current_chat(db)
    rows = [f"{'> ' if chat['id'] == current else ''}{chat['id']}. {' '.join(chat['title'].split())}  "
            f"({len(aihub.history(db, chat['id']))} پیام)" for chat in reversed(aihub.chats(db))]
    if not rows:
        return await aihub.show(event, "هنوز گفتگویی ذخیره نشده است.")
    await aihub.show(event, "گفتگوها:\n\n" + "\n".join(rows) + "\n\nادامه: .AiOpen شماره")


@client.Command(command=r"AiOpen\s+(\d+)")
async def ai_open(event):
    db, cid = event.client.DB, int(event.pattern_match.group(1))
    if not any(chat["id"] == cid for chat in aihub.chats(db)):
        return await aihub.show(event, "این گفتگو پیدا نشد. لیست: .AiChats")
    db.set_key("AI_CHAT", cid)
    last = aihub.history(db, cid)[-2:]
    preview = "\n\n".join(("شما: " if row["role"] == "user" else "پاسخ: ") + row["text"][:500] for row in last)
    await aihub.show(event, f"گفتگوی {cid} باز شد.\n\n{preview}")


@client.Command(command=r"AiDel\s+(\d+)")
async def ai_delete(event):
    db, cid = event.client.DB, int(event.pattern_match.group(1))
    rows = aihub.chats(db)
    if not any(chat["id"] == cid for chat in rows):
        return await aihub.show(event, "این گفتگو پیدا نشد. لیست: .AiChats")
    if aihub.current_chat(db) == cid:
        aihub.new_chat(db)
    db.set_key("AI_CHATS", [chat for chat in rows if chat["id"] != cid])
    db.del_key(f"AI_LOG_{cid}")
    await aihub.show(event, f"گفتگوی {cid} حذف شد.")


async def export_chat(event):
    db = event.client.DB
    rows = aihub.history(db, aihub.current_chat(db))
    if not rows:
        return await aihub.show(event, "گفتگوی فعلی خالی است. لیست: .AiChats")
    articles = "".join(
        f'<article class="{row["role"]}"><b>{html.escape(row.get("by") or "شما")}</b> '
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
        await event.client.send_file(event.chat_id, path, caption="تاریخچه گفتگو")
    await event.delete()


@client.Command(command="AiExport")
async def ai_export(event):
    await export_chat(event)
