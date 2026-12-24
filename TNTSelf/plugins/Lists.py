import os
import tempfile

from TNTSelf import client
from TNTSelf.compat import Button

__NAME__ = "Lists"
__INFO__ = {
    "Help": "Browse, Search, Edit And Export Every List You Saved (With Pages, Per-item Delete And Counts).",
    "Commands": {
        "{CMD}Lists": {"Help": "Open The Lists Panel (Counts, Pages, Delete Item, Clean, Export)."},
        "{CMD}ListSearch <Text>": {"Help": "Search For A Text / ID In All Your Lists."},
        "{CMD}ListExport <Name>": {"Help": "Export A List As A Text File, e.g. ListExport Black Users"},
        "{CMD}ListCount": {"Help": "Show How Many Items Every List Holds."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "main": "**֍ Dear** ( {} )\n\n    **✾ Please Select The List You Want:**",
    "emptylist": "✾ The List Of Your {} Was Empty!",
    "getlist": "**✾ The List Of Your {}:**\n\n",
    "cleanlist": "**✾ The List Of Your {} Has Been Cleaned!**",
    "closelists": "**☻ The Lists Panel Successfully Closed!**",
}

LISTS = {
    "Saves": "SAVED_LIST",
    "Enemies": "ENEMY_LIST",
    "Timers": "TIMER_LIST",
    "Untils": "UNTIL_LIST",
    "White Users": "WHITE_LIST",
    "Black Users": "BLACK_LIST",
    "Names": "NAME_LIST",
    "Bios": "BIO_LIST",
    "Photos": "PHOTO_LIST",
    "Text Times": "TEXTTIME_LIST",
    "Auto Chats": "AUTO_CHATS",
    "Action Chats": "ACTION_CHATS",
    "Reaction Chats": "REACTION_CHATS",
    "Repeats": "REPEAT_LIST",
    "Echo Users": "ECHO_USERS",
    "Love Users": "LOVE_LIST",
    "Love Times": "LOVETIME_LIST",
    "Comment Chats": "COMMENT_CHATS",
    "WelCome Chats": "WELCOME_CHATS",
    "GoodBy Chats": "GOODBY_CHATS",
    "MutePv Users": "MUTEPV_USERS",
    "FilterPv Words": "FILTERPV_WORDS",
    "User Notes": "USER_NOTES",
    "Ignored Translate Chats": "AUTOTR_IGNORE",
}
NAMES = list(LISTS)
PAGE = 8


def _items(db, key):
    data = db.get_key(key)
    if not data:
        return []
    if isinstance(data, dict):
        return [(k, v) for k, v in data.items()]
    if isinstance(data, (list, tuple, set)):
        return [(i, v) for i, v in enumerate(data)]
    return [(0, data)]


def _show(value, limit=60):
    text = str(value).replace("\n", " ")
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _line(key, value, is_dict):
    if is_dict and isinstance(value, (str, int, float)):
        return f"`{_show(key, 30)}` → {_show(value, 50)}"
    return f"`{_show(key if is_dict else value)}`"


def _remove(db, key, index):
    data = db.get_key(key)
    if isinstance(data, dict):
        name = list(data)[index]
        del data[name]
    elif isinstance(data, (list, tuple, set)):
        data = list(data)
        del data[index]
    else:
        return False
    db.set_key(key, data) if data else db.del_key(key)
    return True


def _close():
    return Button.inline(client.STRINGS["inline"]["Close"], data="CloseLists")


async def main_view(event):
    db = event.user.DB
    text = client.getstrings(STRINGS)["main"].format(client.functions.mention(event.user.me))
    total = 0
    buttons = []
    for i, name in enumerate(NAMES):
        count = len(_items(db, LISTS[name]))
        total += count
        buttons.append(Button.inline(f"• {name} ({count}) •", data=f"LPage:{i}:0"))
    buttons = list(client.functions.chunks(buttons, 2))
    buttons.append([Button.inline("🔄 Refresh", data="Lists"), _close()])
    return text + f"\n\n**📦 Total Items:** `{total}`", buttons


async def list_view(event, i, page):
    db = event.user.DB
    name = NAMES[i]
    items = _items(db, LISTS[name])
    if not items:
        return None, None
    is_dict = isinstance(db.get_key(LISTS[name]), dict)
    pages = max(1, (len(items) + PAGE - 1) // PAGE)
    page = max(0, min(page, pages - 1))
    chunk = items[page * PAGE:(page + 1) * PAGE]
    text = client.getstrings(STRINGS)["getlist"].format(name) + f"**Page {page + 1}/{pages}** · `{len(items)}` Items\n\n"
    buttons = []
    for n, (key, value) in enumerate(chunk):
        idx = page * PAGE + n
        text += f"**{idx + 1} -** {_line(key, value, is_dict)}\n"
        buttons.append(Button.inline(f"🗑 {idx + 1}", data=f"LDel:{i}:{page}:{idx}"))
    rows = list(client.functions.chunks(buttons, 4))
    nav = []
    if page > 0:
        nav.append(Button.inline("⬅️", data=f"LPage:{i}:{page - 1}"))
    nav.append(Button.inline(f"{page + 1}/{pages}", data="Empty:lists"))
    if page < pages - 1:
        nav.append(Button.inline("➡️", data=f"LPage:{i}:{page + 1}"))
    rows.append(nav)
    rows.append([Button.inline(client.STRINGS["inline"]["Clean"], data=f"LClean:{i}"), Button.inline("📤 Export", data=f"LExport:{i}")])
    rows.append([Button.inline(client.STRINGS["inline"]["Back"], data="Lists"), _close()])
    return text, rows


@client.Command(command="Lists")
async def lists(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "Lists")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="Lists")
async def inlinelists(event):
    text, buttons = await main_view(event)
    await event.answer([event.builder.article("TNTSelf - Lists", text=text, buttons=buttons)])


@client.Callback(data="Lists")
async def calllists(event):
    text, buttons = await main_view(event)
    await event.edit(text=text, buttons=buttons)


async def _open(event, i, page):
    text, rows = await list_view(event, i, page)
    if text is None:
        return await event.answer(client.getstrings(STRINGS)["emptylist"].format(NAMES[i]), alert=True)
    await event.edit(text=text, buttons=rows)


@client.Callback(data=r"LPage:(\d+):(\d+)")
async def lpage(event):
    i, page = int(event.data_match.group(1)), int(event.data_match.group(2))
    if i < len(NAMES):
        await _open(event, i, page)


@client.Callback(data="GetList\\:(.*)")  # backwards compatible with old panels
async def getlistitems(event):
    name = event.data_match.group(1).decode("utf-8")
    if name in LISTS:
        await _open(event, NAMES.index(name), 0)


@client.Callback(data=r"LDel:(\d+):(\d+):(\d+)")
async def ldel(event):
    i, page, idx = (int(event.data_match.group(n)) for n in (1, 2, 3))
    try:
        _remove(event.user.DB, LISTS[NAMES[i]], idx)
    except Exception:
        return await event.answer("Item Not Found.", alert=True)
    text, rows = await list_view(event, i, page)
    if text is None:
        text, rows = await main_view(event)
    await event.edit(text=text, buttons=rows)


@client.Callback(data=r"LClean:(\d+)")
async def lclean(event):
    i = int(event.data_match.group(1))
    rows = [[Button.inline("✅ Yes, Clean", data=f"LCleanY:{i}"), Button.inline("❌ No", data=f"LPage:{i}:0")]]
    await event.edit(text=f"**⚠️ Clean The Whole List** `{NAMES[i]}`**?**", buttons=rows)


@client.Callback(data=r"LCleanY:(\d+)")
async def lcleanyes(event):
    i = int(event.data_match.group(1))
    event.user.DB.del_key(LISTS[NAMES[i]])
    await event.edit(text=client.getstrings(STRINGS)["cleanlist"].format(NAMES[i]), buttons=[[Button.inline(client.STRINGS["inline"]["Back"], data="Lists"), _close()]])


@client.Callback(data="CleanList\\:(.*)")  # backwards compatible
async def cleanlist(event):
    name = event.data_match.group(1).decode("utf-8")
    if name in LISTS:
        event.user.DB.del_key(LISTS[name])
        await event.edit(text=client.getstrings(STRINGS)["cleanlist"].format(name))


async def _export(db, name):
    items = _items(db, LISTS[name])
    is_dict = isinstance(db.get_key(LISTS[name]), dict)
    lines = [f"{name} — {len(items)} Items", ""]
    for n, (key, value) in enumerate(items, 1):
        lines.append(f"{n}. {key} -> {value}" if is_dict else f"{n}. {value}")
    return "\n".join(lines)


async def _send_export(client_, chat_id, db, name):
    path = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", prefix=name.replace(" ", "_") + "_", delete=False) as fh:
            fh.write(await _export(db, name))
            path = fh.name
        await client_.send_file(chat_id, path, caption=f"📤 **{name}**")
    finally:
        if path and os.path.exists(path):
            os.remove(path)


@client.Callback(data=r"LExport:(\d+)")
async def lexport(event):
    name = NAMES[int(event.data_match.group(1))]
    if not _items(event.user.DB, LISTS[name]):
        return await event.answer("The List Is Empty.", alert=True)
    chat = getattr(event, "chat_id", None) or event.user.me.id
    try:
        await _send_export(event.user, chat if chat else "me", event.user.DB, name)
        await event.answer("Exported ✅")
    except Exception as exc:
        await event.answer("Export Failed: " + str(exc)[:120], alert=True)


@client.Callback(data="CloseLists")
async def closelists(event):
    await event.edit(text=client.getstrings(STRINGS)["closelists"])


# ---- text commands ------------------------------------------------------------
@client.Command(command="ListCount")
async def listcount(event):
    db = event.client.DB
    lines = ["**📦 Lists:**\n"]
    for name in NAMES:
        count = len(_items(db, LISTS[name]))
        if count:
            lines.append(f"• {name}: `{count}`")
    await event.edit("\n".join(lines) if len(lines) > 1 else "**📭 All Lists Are Empty.**")


@client.Command(command=r"ListSearch (.+)")
async def listsearch(event):
    query = event.pattern_match.group(1).strip().lower()
    db = event.client.DB
    out = []
    for name in NAMES:
        for key, value in _items(db, LISTS[name]):
            if query in str(key).lower() or query in str(value).lower():
                out.append(f"• **{name}:** `{_show(key if isinstance(db.get_key(LISTS[name]), dict) else value, 50)}`")
    await event.edit(("**🔎 Results:**\n\n" + "\n".join(out[:60])) if out else f"**⚠️ Nothing Found For** `{query}`")


@client.Command(command=r"ListExport (.+)")
async def listexport(event):
    wanted = event.pattern_match.group(1).strip().lower()
    name = next((n for n in NAMES if n.lower() == wanted or n.lower().replace(" ", "") == wanted.replace(" ", "")), None)
    if not name:
        return await event.edit("**⚠️ Unknown List.** Names: " + ", ".join(f"`{n}`" for n in NAMES))
    if not _items(event.client.DB, LISTS[name]):
        return await event.edit("**" + client.getstrings(STRINGS)["emptylist"].format(name) + "**")
    await _send_export(event.client, event.chat_id, event.client.DB, name)
    await event.delete()


@client.Callback(data="Empty:lists")
async def emptylists(event):
    await event.answer()
