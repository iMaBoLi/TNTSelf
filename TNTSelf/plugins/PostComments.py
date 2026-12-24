import asyncio
import csv
import html
import json
import os
import re
import secrets
from collections import Counter

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill

from TNTSelf import client
from TNTSelf.functions.links import parse_message_link
from TNTSelf.theme import untouched

__NAME__ = "Post Comments"
__INFO__ = {
    "Help": "To Get The Comments Of A Channel Post As HTML, JSON And Excel!",
    "Commands": {
        "{CMD}Comments <Link>": {
            "Help": "To Get HTML, JSON And Excel Files Of The Comments",
            "Input": {"<Link>": "Channel Post Link"},
            "Note": "Or Reply To The Post. The Files Are Sent To Your Saved Messages.",
        },
        "{CMD}Comments <Link> <Format>": {"Help": "To Choose The Files", "Input": {"<Format>": "html - json - excel - csv - txt - all"}},
        "{CMD}Comments <Link> <Count>": {"Help": "To Get Only The Last Comments"},
        "{CMD}Comments <Link> word <Text>": {"Help": "To Get Comments Containing A Text"},
        "{CMD}Comments <Link> here": {"Help": "To Send The Files In This Chat"},
        "{CMD}CommentUsers <Link>": {"Help": "To Get The People Who Commented, With Their Counts"},
        "{CMD}CommentStats <Link>": {"Help": "To Get Totals And Top Commenters"},
        "{CMD}CommentWinner <Link> <Count>": {"Help": "To Pick Random Commenters ( One Chance Each )"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "getting": "**{STR} Getting The Comments ...**",
    "progress": "**{STR} Getting The Comments ...** ( `{}` )",
    "badlink": "**{STR} Please Enter A Post Link Or Reply To The Post!**",
    "empty": "**{STR} There Is No Comment!**",
    "option": "**{STR} The Option** ( `{}` ) **Is Not Available!**",
    "done": "**{STR} Exported** ( `{}` ) **Comments!**\n**{STR} The Files Are Sent To {}.**",
    "error": "**{STR} The Comments Are Not Received!**\n**{STR} Error:** ( `{}` )",
    "stats": "**{STR} Comment Stats:**\n\n**Comments:** ( `{}` )\n**People:** ( `{}` )\n**Replies:** ( `{}` )\n**With Media:** ( `{}` )\n\n**{STR} Top Commenters:**\n{}",
    "users": "**{STR} People Who Commented:** ( `{}` )\n\n{}",
    "winner": "**{STR} The Winners Of** ( `{}` ) **People:**\n\n{}",
}

FORMATS = {"html", "json", "excel", "csv", "txt"}
ALIASES = {"xlsx": "excel", "xls": "excel"}
COLUMNS = ("number", "id", "date", "user_id", "name", "username", "text", "media", "reply_to", "reactions", "link")


def text(name):
    return client.getstrings(STRINGS)[name]


def row_of(message, number):
    user, chat = message.from_user, message.sender_chat
    if user:
        name = " ".join(part for part in (user.first_name, user.last_name) if part) or "Deleted Account"
        user_id, username = user.id, user.username
    else:
        name = getattr(chat, "title", None) or "Unknown"
        user_id, username = getattr(chat, "id", None), getattr(chat, "username", None)
    reactions = getattr(getattr(message, "reactions", None), "reactions", None) or []
    return {
        "number": number,
        "id": message.id,
        "date": message.date.strftime("%Y-%m-%d %H:%M:%S") if message.date else "",
        "user_id": user_id,
        "name": name,
        "username": username or "",
        "text": str(message.text or message.caption or ""),
        "media": message.media.value if message.media else "",
        "reply_to": message.reply_to_message_id if message.reply_to_top_message_id else None,
        "reactions": sum(getattr(item, "count", 0) or 0 for item in reactions),
        "link": message.link or "",
    }


async def collect(event, chat, post_id, limit=0):
    """Comments of a post, oldest first."""
    messages = []
    async for message in event.client.get_discussion_replies(chat, post_id, limit=limit):
        if message.service or getattr(message, "empty", False):
            continue
        messages.append(message)
        if len(messages) % 500 == 0:
            await event.edit(text("progress").format(len(messages)))
    messages.sort(key=lambda item: item.id)
    return [row_of(message, number) for number, message in enumerate(messages, 1)]


async def target_post(event, words):
    """The post from a link argument, or from the replied message."""
    if words and (parsed := parse_message_link(words[0])):
        words.pop(0)
        return parsed
    reply = event.reply_message
    if not reply:
        return None
    # A post copied into the discussion group keeps a pointer to the channel post.
    origin = reply.forward_origin
    if event.is_group and getattr(origin, "chat", None) and getattr(origin, "message_id", None):
        return origin.chat.id, origin.message_id
    return event.chat_id, reply.id


def write_html(path, rows, title, link):
    cards = []
    for row in rows:
        media = f'<span class="tag">{html.escape(row["media"])}</span>' if row["media"] else ""
        likes = f'<span class="tag">♥ {row["reactions"]}</span>' if row["reactions"] else ""
        url = f'<a href="{html.escape(row["link"])}">↗</a>' if row["link"] else ""
        handle = f'@{row["username"]}' if row["username"] else str(row["user_id"] or "")
        cards.append(
            f'<article id="m{row["id"]}"><header><b dir="auto">{html.escape(row["name"])}</b> '
            f'<small>{html.escape(handle)}</small></header><p dir="auto">{html.escape(row["text"])}</p>'
            f'<footer>#{row["number"]} · {row["date"]} {media} {likes} {url}</footer></article>')
    page = f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><style>
:root{{--bg:#0e1621;--card:#182533;--text:#f5f5f5;--muted:#8b9bab;--accent:#6ab3f3}}
body.light{{--bg:#eef1f4;--card:#fff;--text:#111;--muted:#667781;--accent:#027eb5}}
body{{margin:0;background:var(--bg);color:var(--text);font-family:Vazirmatn,Segoe UI,Tahoma,sans-serif}}
main{{max-width:760px;margin:auto;padding:12px}}a{{color:var(--accent)}}
input,button{{padding:10px;border-radius:10px;border:0;background:var(--card);color:var(--text)}}
input{{width:65%}}article{{background:var(--card);border-radius:14px;padding:10px 14px;margin:10px 0}}
p{{white-space:pre-wrap;overflow-wrap:anywhere;margin:6px 0}}small,footer{{color:var(--muted);font-size:12px}}
header b{{color:var(--accent)}}.tag{{margin-inline-start:6px}}</style></head><body><main>
<h2 dir="auto">{html.escape(title)}</h2><p>{len(rows)} Comments · <a href="{html.escape(link)}">Post</a></p>
<input id="q" placeholder="Search"> <button onclick="flip()">Order</button>
<button onclick="document.body.classList.toggle('light')">Theme</button><section id="list">{''.join(cards)}</section>
</main><script>
q.oninput=()=>{{const v=q.value.toLowerCase();for(const a of list.children)a.hidden=!a.textContent.toLowerCase().includes(v)}};
function flip(){{list.append(...[...list.children].reverse())}}
</script></body></html>"""
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(page)


def write_json(path, rows, title, link):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"chat": title, "post": link, "count": len(rows), "comments": rows},
                  handle, ensure_ascii=False, indent=2)


def top_users(rows):
    counts = Counter(row["user_id"] for row in rows)
    people = {row["user_id"]: row for row in rows}
    return [(people[user_id], count) for user_id, count in counts.most_common()]


def write_excel(path, rows, title, link):
    book = Workbook()
    comments = book.active
    comments.title = "Comments"
    people = book.create_sheet("Users")

    def fill(sheet, header, records, widths):
        sheet.append(header)
        for record in records:
            sheet.append([ILLEGAL_CHARACTERS_RE.sub("", v)[:32000] if isinstance(v, str) else v for v in record])
            for cell in sheet[sheet.max_row]:
                if cell.data_type == "f":
                    cell.data_type = "s"  # a comment starting with "=" is text, never a formula
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="2481CC")
        for index, width in enumerate(widths):
            sheet.column_dimensions[chr(ord("A") + index)].width = width
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions

    fill(comments, [name.replace("_", " ").title() for name in COLUMNS],
         [[row[name] for name in COLUMNS] for row in rows], (8, 10, 20, 16, 24, 18, 70, 12, 10, 10, 36))
    fill(people, ["User Id", "Name", "Username", "Comments"],
         [[row["user_id"], row["name"], row["username"], count] for row, count in top_users(rows)], (16, 30, 22, 12))
    book.save(path)


def write_csv(path, rows, title, link):
    def safe(value):
        return "'" + value if isinstance(value, str) and value.startswith(("=", "+", "-", "@")) else value

    with open(path, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(COLUMNS)
        writer.writerows([safe(row[name]) for name in COLUMNS] for row in rows)


def write_txt(path, rows, title, link):
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(f"{title}\n{link}\n{len(rows)} Comments\n\n")
        for row in rows:
            handle.write(f"[{row['date']}] {row['name']} ( {row['user_id']} ):\n{row['text'] or row['media']}\n\n")


WRITERS = {"html": (write_html, "html"), "json": (write_json, "json"), "excel": (write_excel, "xlsx"),
           "csv": (write_csv, "csv"), "txt": (write_txt, "txt")}


@client.Command(command=r"Comments(?:\s+([\s\S]+))?")
async def comments(event):
    words = (event.pattern_match.group(1) or "").split()
    post = await target_post(event, words)
    if not post:
        return await event.edit(text("badlink"))
    formats, limit, needle, here = [], 0, None, False
    while words:
        word = words.pop(0).lower()
        word = ALIASES.get(word, word)
        if word in FORMATS:
            formats.append(word)
        elif word == "all":
            formats = sorted(FORMATS)
        elif word.isdigit():
            limit = int(word)
        elif word == "word" and words:
            needle = " ".join(words).casefold()
            words.clear()
        elif word == "here":
            here = True
        else:
            return await event.edit(text("option").format(word[:50]))
    await event.edit(text("getting"))
    paths = []
    try:
        chat = await event.client.get_chat(post[0])
        rows = await collect(event, chat.id, post[1], limit)
        if needle:
            rows = [row for row in rows if needle in row["text"].casefold()]
        if not rows:
            return await event.edit(text("empty"))
        title = chat.title or str(chat.id)
        link = (f"https://t.me/{chat.username}/{post[1]}" if chat.username
                else f"https://t.me/c/{str(chat.id)[4:]}/{post[1]}")
        stem = os.path.join(event.client.PATH, f"Comments-{post[1]}-{secrets.token_hex(3)}")
        destination = event.chat_id if here else "me"
        for name in dict.fromkeys(formats or ["html", "json", "excel"]):
            writer, extension = WRITERS[name]
            path = f"{stem}.{extension}"
            paths.append(path)
            await asyncio.to_thread(writer, path, rows, title, link)
            with untouched():
                await event.client.send_document(destination, path, caption=f"֍ Comments ( {len(rows)} )\n{link}")
        await event.edit(text("done").format(len(rows), "This Chat" if here else "Saved Messages"))
    except Exception as exc:
        await event.edit(text("error").format(str(exc)[:200]))
    finally:
        for path in paths:
            if os.path.exists(path):
                os.remove(path)


def mention(row):
    name = re.sub(r"[\[\]]", "", row["name"])
    if row["username"]:
        return f"[{name}](https://t.me/{row['username']})"
    return f"[{name}](tg://user?id={row['user_id']})"


@client.Command(command=r"Comment(Users|Stats|Winner)(?:\s+([\s\S]+))?")
async def commentpeople(event):
    words = (event.pattern_match.group(2) or "").split()
    post = await target_post(event, words)
    if not post:
        return await event.edit(text("badlink"))
    await event.edit(text("getting"))
    try:
        rows = await collect(event, post[0], post[1])
    except Exception as exc:
        return await event.edit(text("error").format(str(exc)[:200]))
    if not rows:
        return await event.edit(text("empty"))
    ranked = top_users(rows)
    listed = [f"**{i} -** {mention(row)} ( `{count}` )" for i, (row, count) in enumerate(ranked, 1)]
    mode = event.pattern_match.group(1).lower()
    if mode == "users":
        body = "\n".join(listed[:60])
        return await event.edit(text("users").format(len(ranked), body))
    if mode == "stats":
        return await event.edit(text("stats").format(
            len(rows), len(ranked), sum(1 for row in rows if row["reply_to"]),
            sum(1 for row in rows if row["media"]), "\n".join(listed[:10])))
    count = int(words[0]) if words and words[0].isdigit() else 1
    # Only real accounts can win.
    people = [row for row, _ in ranked if row["user_id"] and row["user_id"] > 0]
    winners = secrets.SystemRandom().sample(people, min(max(count, 1), len(people), 20))
    body = "\n".join(f"**{i} -** {mention(row)}" for i, row in enumerate(winners, 1))
    await event.edit(text("winner").format(len(people), body))
