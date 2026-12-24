"""Export the messages of a chat to a themed, searchable HTML page (or TXT / JSON).

The page is self contained: every language and emoji is drawn by the browser, each message
takes its own direction and all themes can be switched inside the page.
"""
import base64
import html
import json
import os
import shutil

import jdatetime

from TNTSelf import client
from TNTSelf.theme import untouched

__NAME__ = "Export Chat"
__INFO__ = {
    "Help": "To Export Chat Messages As A Themed Page!",
    "Commands": {
        "{CMD}ExportChat <Count>": {"Help": "To Export Last Messages Of This Chat", "Input": {"<Count>": "Messages ( 1-5000 ) Default: 200"}, "Note": "The File Is Sent To Your Saved Messages. Reply To A Message To Export From It."},
        "{CMD}ExportChat <Count> <Theme>": {"Help": "To Export With A Theme"},
        "{CMD}ExportChat <Count> media": {"Help": "To Put Photos, Stickers And Voices Inside The Page"},
        "{CMD}ExportChat <Count> <Txt-Json>": {"Help": "To Export As Text Or Json File"},
        "{CMD}SetExportTheme <Theme>": {"Help": "To Set The Default Theme"},
        "{CMD}ExportThemes": {"Help": "To List The Themes"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "unknown": "**{STR} The Option** ( `{}` ) **Is Not Available!** ( `.ExportThemes` )",
    "exporting": "**{STR} Exporting The Chat ...**",
    "empty": "**{STR} There Is No Message To Export!**",
    "done": "**{STR} Exported** ( `{}` ) **Messages!**\n**{STR} The File Is Sent To Your Saved Messages.**",
    "error": "**{STR} The Chat Is Not Exported!**\n**{STR} Error:** ( `{}` )",
    "set": "**{STR} The Default Export Theme Was Set To** ( `{}` )",
    "list": "**{STR} The Export Themes :**\n\n{}\n\n**{STR} Default :** ( `{}` )",
}

KEY = "EXPORT_THEME"
DEFAULT_COUNT, MAX_COUNT = 200, 5000
MAX_FILE = 3 * 1024 * 1024      # one embedded media
MAX_MEDIA = 30 * 1024 * 1024    # all embedded media of one page
# page background, bubble, own bubble, text, muted text, accent
THEMES = {
    "telegram": ("#c6d8b6", "#ffffff", "#effdde", "#111111", "#6d7f8f", "#2481cc"),
    "night": ("#0e1621", "#182533", "#2b5278", "#f5f5f5", "#8b9bab", "#6ab3f3"),
    "light": ("#f0f2f5", "#ffffff", "#d9fdd3", "#111b21", "#667781", "#027eb5"),
    "galaxy": ("linear-gradient(160deg,#1a0b3d,#3b1f77,#123a78)", "#ffffff1a", "#ffffff33", "#ffffff", "#c3b8ee", "#ffd6ff"),
    "neon": ("#07070d", "#12121f", "#1b1030", "#e8fdff", "#7a8a99", "#00f0ff"),
    "sunset": ("linear-gradient(160deg,#ff5f6d,#ffc371)", "#fff7f0", "#ffe3d1", "#2b0f14", "#8a5a50", "#c2185b"),
    "ocean": ("linear-gradient(160deg,#0f2027,#2c8c99)", "#123f4d", "#1c6673", "#f0ffff", "#a9d6da", "#8ff7e8"),
    "rose": ("#ffe4ee", "#ffffff", "#ffd1e1", "#4a1d2f", "#a5657c", "#c2185b"),
    "gold": ("#0f0e0b", "#1d1a13", "#2e2716", "#f7ecd0", "#a8946a", "#ffd25a"),
    "matrix": ("#010601", "#061306", "#0b220b", "#39ff6a", "#1f9e45", "#b6ffc8"),
    "paper": ("#e9dcbc", "#f8f0da", "#efe2bd", "#3b2f20", "#8d7b60", "#8a3b12"),
    "persian": ("#05323a", "#0a4f58", "#12707a", "#fdf6e3", "#9fc7c4", "#f4c95d"),
}
NAME_COLORS = ["#e17076", "#faa774", "#a695e7", "#7bc862", "#6ec9cb", "#65aadd", "#ee7aae"]

PAGE = """<!doctype html>
<html data-theme="{theme}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
{themes}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg) fixed;color:var(--text);font:15px/1.6 Vazirmatn,system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif,"Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji"}}
header{{position:sticky;top:0;z-index:1;display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:10px 16px;background:var(--bubble);backdrop-filter:blur(12px);box-shadow:0 2px 8px #0003}}
header h1{{font-size:17px;margin:0;flex:1}}
input,select{{font:inherit;padding:4px 10px;border-radius:10px;border:1px solid var(--muted);background:transparent;color:inherit}}
option{{color:#000}}
main{{max-width:760px;margin:auto;padding:16px}}
.day,.service{{display:table;margin:14px auto;padding:2px 14px;border-radius:14px;background:#0005;color:#fff;font-size:13px}}
.msg{{width:fit-content;max-width:88%;margin:6px 0;padding:8px 12px;border-radius:16px 16px 16px 4px;background:var(--bubble);box-shadow:0 1px 3px #0004;overflow-wrap:anywhere}}
.msg.out{{margin-left:auto;border-radius:16px 16px 4px 16px;background:var(--own)}}
.msg:target{{outline:2px solid var(--accent)}}
.name{{font-weight:700}}
.reply,.forward,blockquote{{display:block;margin:4px 0;padding:2px 10px;border-inline-start:3px solid var(--accent);color:var(--muted);text-decoration:none}}
.text{{white-space:pre-wrap}}
.meta{{text-align:end;font-size:12px;color:var(--muted)}}
.reactions span{{display:inline-block;margin:4px 4px 0 0;padding:0 8px;border-radius:12px;border:1px solid var(--accent);font-size:13px}}
a{{color:var(--accent)}}
code,pre{{font-family:ui-monospace,monospace;background:#8883;border-radius:6px;padding:0 4px}}
pre{{display:block;padding:8px;direction:ltr;text-align:left;white-space:pre-wrap}}
.spoiler{{filter:blur(5px);cursor:pointer}} .spoiler:hover,.spoiler:active{{filter:none}}
img,video,audio{{display:block;max-width:100%;border-radius:10px;margin:4px 0}}
img{{max-height:420px}} img.sticker{{max-height:180px}}
.media{{color:var(--accent);white-space:pre-wrap}}
</style>
</head>
<body>
<header>
<h1 dir="auto">{title}</h1>
<input id="search" placeholder="Search..." dir="auto">
<select id="theme">{options}</select>
</header>
<main>
{body}
</main>
<script>
var root = document.documentElement, pick = document.getElementById("theme");
pick.value = root.dataset.theme;
pick.onchange = function () {{ root.dataset.theme = pick.value; }};
document.getElementById("search").oninput = function () {{
  var word = this.value.toLowerCase();
  document.querySelectorAll(".msg").forEach(function (item) {{
    item.style.display = item.textContent.toLowerCase().includes(word) ? "" : "none";
  }});
}};
</script>
</body>
</html>
"""

TAGS = {"BOLD": "b", "ITALIC": "i", "UNDERLINE": "u", "STRIKETHROUGH": "s", "CODE": "code", "PRE": "pre",
        "BLOCKQUOTE": "blockquote", "EXPANDABLE_BLOCKQUOTE": "blockquote"}
# Outermost first.
ORDER = ["BLOCKQUOTE", "EXPANDABLE_BLOCKQUOTE", "PRE", "TEXT_LINK", "URL", "TEXT_MENTION", "BOLD", "ITALIC",
         "UNDERLINE", "STRIKETHROUGH", "CODE", "SPOILER"]


def rich(text, entities):
    """Message text with its formatting as HTML (entity offsets are UTF-16 units)."""
    encoded = text.encode("utf-16-le")
    spans = [(e.offset, e.offset + e.length, e) for e in entities or [] if getattr(e.type, "name", "") in ORDER]
    points = sorted({0, len(encoded) // 2, *(p for start, end, _ in spans for p in (start, end))})
    result, opened = "", []
    for start, end in zip(points, points[1:]):
        piece = encoded[start * 2:end * 2].decode("utf-16-le", "replace")
        active = sorted((e for a, b, e in spans if a <= start and end <= b), key=lambda e: ORDER.index(e.type.name))
        keep = 0
        while keep < len(opened) and keep < len(active) and opened[keep][0] is active[keep]:
            keep += 1
        result += "".join(close for _, close in reversed(opened[keep:]))
        del opened[keep:]
        for entity in active[keep:]:
            kind = entity.type.name
            if kind in ("TEXT_LINK", "URL", "TEXT_MENTION"):
                if kind == "TEXT_MENTION":
                    url = f"tg://user?id={entity.user.id}" if entity.user else ""
                elif kind == "TEXT_LINK":
                    url = entity.url or ""
                else:
                    url = encoded[entity.offset * 2:(entity.offset + entity.length) * 2].decode("utf-16-le", "replace")
                    url = url if "://" in url else "https://" + url
                # Never let a message put a script link into the page.
                if not url.lower().startswith(("http://", "https://", "tg://", "mailto:")):
                    url = "#"
                tags = (f'<a href="{html.escape(url)}">', "</a>")
            elif kind == "SPOILER":
                tags = ('<span class="spoiler">', "</span>")
            else:
                tags = (f"<{TAGS[kind]}>", f"</{TAGS[kind]}>")
            result += tags[0]
            opened.append((entity, tags[1]))
        result += html.escape(piece)
    return result + "".join(close for _, close in reversed(opened))


def name_of(message):
    user = message.from_user
    if user:
        return user.id, " ".join(p for p in (user.first_name, user.last_name) if p) or "Deleted Account"
    chat = message.sender_chat or message.chat
    return chat.id, chat.title or chat.first_name or "Chat"


def forwarded(message):
    origin = getattr(message, "forward_origin", None)
    if not origin:
        return ""
    user = getattr(origin, "sender_user", None)
    chat = getattr(origin, "sender_chat", None) or getattr(origin, "chat", None)
    return (user.first_name if user else chat.title if chat else getattr(origin, "sender_user_name", None)) or "-"


def media_label(message):
    kind = getattr(message.media, "value", "")
    media = getattr(message, kind, None) if kind else None
    if not media or kind.startswith("web_page"):
        return ""
    label = f"[{kind.replace('_', ' ').title()}]"
    if kind == "poll":
        return "\n".join([f"📊 {media.question}"] + [f"▫️ {o.text} ({o.voter_count})" for o in media.options])
    if kind == "contact":
        return f"{label} {media.first_name} {media.phone_number}"
    if kind == "location":
        return f"{label} {media.latitude}, {media.longitude}"
    if kind == "venue":
        return f"{label} {media.title} - {media.address}"
    if kind == "dice":
        return f"{media.emoji} {media.value}"
    detail = getattr(media, "file_name", None) or getattr(media, "title", None) or getattr(media, "emoji", None) or ""
    return f"{label} {detail}".strip()


async def embed(app, message, folder, budget):
    """The photo, sticker, voice or video note of a message as a data URI tag, or ""."""
    kind = getattr(message.media, "value", "")
    media = getattr(message, kind, None) if kind else None
    moving = kind == "sticker" and (media.is_animated or media.is_video)
    types = {"photo": "image/jpeg", "voice": "audio/ogg", "video_note": "video/mp4", "sticker": "image/webp"}
    size = getattr(media, "file_size", 0) or 0
    if kind not in types or moving or size > min(MAX_FILE, budget[0]):
        return ""
    try:
        path = await app.download_media(media.file_id, file_name=f"{folder}{message.id}")
        with open(path, "rb") as stream:
            data = stream.read()
        os.remove(path)
    except Exception as error:
        client.LOGS.debug("Export media failed: %s", error)
        return ""
    budget[0] -= len(data)
    source = f"data:{types[kind]};base64,{base64.b64encode(data).decode()}"
    if kind == "voice":
        return f'<audio controls src="{source}"></audio>'
    if kind == "video_note":
        return f'<video controls src="{source}" style="border-radius:50%;width:240px"></video>'
    return f'<img class="{kind}" src="{source}" alt="">'


def day_of(date):
    try:
        jalali = jdatetime.date.fromgregorian(date=date.date()).strftime("%Y/%m/%d")
    except ValueError:
        return date.strftime("%Y-%m-%d")
    return f"{date:%Y-%m-%d} • {jalali}"


async def page(app, messages, title, theme, folder, with_media):
    ids = {message.id for message in messages}
    budget, day, body = [MAX_MEDIA], None, []
    for message in messages:
        date = message.date
        if date and date.date() != day:
            day = date.date()
            body.append(f'<div class="day">{day_of(date)}</div>')
        sender, name = name_of(message)
        if message.service:
            what = str(getattr(message.service, "value", message.service)).replace("_", " ").title()
            body.append(f'<div class="service" dir="auto">{html.escape(name)} : {html.escape(what)}</div>')
            continue
        out = " out" if message.outgoing else ""
        parts = [f'<div class="msg{out}" id="m{message.id}">',
                 f'<div class="name" dir="auto" style="color:{NAME_COLORS[abs(sender) % len(NAME_COLORS)]}">{html.escape(name)}</div>']
        origin = forwarded(message)
        if origin:
            parts.append(f'<div class="forward" dir="auto">Forwarded From {html.escape(origin)}</div>')
        reply = message.reply_to_message
        if reply and not reply.service:
            preview = str(reply.text or reply.caption or media_label(reply))[:100]
            anchor = f' href="#m{reply.id}"' if reply.id in ids else ""
            parts.append(f'<a class="reply" dir="auto"{anchor}><b>{html.escape(name_of(reply)[1])}</b><br>{html.escape(preview)}</a>')
        shown = await embed(app, message, folder, budget) if with_media else ""
        if shown:
            parts.append(shown)
        elif media_label(message):
            parts.append(f'<div class="media" dir="auto">{html.escape(media_label(message))}</div>')
        text = str(message.text or message.caption or "")
        if text:
            entities = message.entities if message.text else message.caption_entities
            parts.append(f'<div class="text" dir="auto">{rich(text, entities)}</div>')
        found = getattr(message.reactions, "reactions", None)
        if found:
            parts.append('<div class="reactions">' + "".join(
                f"<span>{html.escape(r.emoji or '⭐')} {r.count}</span>" for r in found) + "</div>")
        edited = "edited • " if message.edit_date else ""
        parts.append(f'<div class="meta">{edited}{date:%H:%M}</div></div>' if date else "</div>")
        body.append("".join(parts))
    themes = "\n".join(
        f'[data-theme="{key}"]{{--bg:{bg};--bubble:{bubble};--own:{own};--text:{text};--muted:{muted};--accent:{accent}}}'
        for key, (bg, bubble, own, text, muted, accent) in THEMES.items())
    options = "".join(f'<option value="{key}">{key.title()}</option>' for key in THEMES)
    return PAGE.format(title=html.escape(title), theme=theme, themes=themes, options=options, body="\n".join(body))


def as_text(messages):
    return "\n".join(
        f"[{m.date:%Y-%m-%d %H:%M}] {name_of(m)[1]}: "
        + " ".join(part for part in (media_label(m), str(m.text or m.caption or "")) if part)
        for m in messages if not m.service)


def as_json(messages):
    return json.dumps([
        {"id": m.id, "date": m.date.isoformat() if m.date else None, "sender_id": name_of(m)[0],
         "sender": name_of(m)[1], "text": str(m.text or m.caption or ""), "media": media_label(m) or None,
         "reply_to": m.reply_to_message_id}
        for m in messages if not m.service], ensure_ascii=False, indent=2)


@client.Command(command=r"ExportChat((?:\s+\w+){0,3})", allowedits=False)
async def export_chat(event):
    app = event.client
    theme = app.DB.get_key(KEY) or "telegram"
    count, kind, with_media = DEFAULT_COUNT, "html", False
    for argument in (event.pattern_match.group(1) or "").split():
        argument = argument.lower()
        if argument.isdigit():
            count = max(1, min(MAX_COUNT, int(argument)))
        elif argument in THEMES:
            theme = argument
        elif argument in ("html", "txt", "json"):
            kind = argument
        elif argument == "media":
            with_media = True
        else:
            return await event.edit(client.getstrings(STRINGS)["unknown"].format(argument))
    first = event.reply_to_message_id
    await event.edit(client.getstrings(STRINGS)["exporting"])
    folder = f"{app.PATH}export/{event.chat_id}_{event.id}/"
    os.makedirs(folder, exist_ok=True)
    try:
        messages = []
        # Newest first; with a reply, walk back until the replied message.
        async for message in app.get_chat_history(event.chat_id, limit=MAX_COUNT + 1 if first else count + 1):
            if first and message.id < first:
                break
            if message.id != event.id and not message.empty:
                messages.append(message)
        messages = messages[::-1][:count] if first else messages[:count][::-1]
        if not messages:
            return await event.edit(client.getstrings(STRINGS)["empty"])
        chat = event.chat
        title = chat.title or " ".join(p for p in (chat.first_name, chat.last_name) if p) or str(chat.id)
        if kind == "html":
            content = await page(app, messages, title, theme, folder, with_media)
        else:
            content = as_text(messages) if kind == "txt" else as_json(messages)
        path = f"{folder}chat_{abs(event.chat_id)}.{kind}"
        with open(path, "w", encoding="utf-8", errors="replace") as stream:
            stream.write(content)
        with untouched():
            await app.send_document("me", path, caption=f"**{title}** - `{len(messages)}`")
        await event.edit(client.getstrings(STRINGS)["done"].format(len(messages)))
    except Exception as error:
        client.LOGS.warning("Chat export failed: %s", error)
        await event.edit(client.getstrings(STRINGS)["error"].format(str(error)[:200]))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


@client.Command(command=r"SetExportTheme\s+(\w+)")
async def export_theme(event):
    theme = event.pattern_match.group(1).lower()
    if theme not in THEMES:
        return await event.edit(client.getstrings(STRINGS)["unknown"].format(theme))
    event.client.DB.set_key(KEY, theme)
    await event.edit(client.getstrings(STRINGS)["set"].format(theme))


@client.Command(command="ExportThemes")
async def export_themes(event):
    names = "\n".join(f"**{client.STR} -** `{name}`" for name in THEMES)
    current = event.client.DB.get_key(KEY) or "telegram"
    await event.edit(client.getstrings(STRINGS)["list"].format(names, current))
