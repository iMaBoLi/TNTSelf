import time
from datetime import datetime
from zoneinfo import ZoneInfo

from TNTSelf import client
from TNTSelf.functions.strings import hbold

__NAME__ = "Notes"
__INFO__ = {
    "Help": "To Keep Quick Personal Notes In Self, Add, Read, Search, Pin And Delete Them!",
    "Commands": {
        "{CMD}NoteAdd <Text>": {
            "Help": "To Save A New Note ( Or Reply To A Message To Save Its Text )",
            "Input": {"<Text>": "Your Note Text"},
            "Reply": ["Text"]
        },
        "{CMD}Notes [Word]": {
            "Help": "To Show All Notes Or Only The Notes That Contain The Word",
            "Input": {"[Word]": "Search Word ( Optional )"}
        },
        "{CMD}Note <Num>": {
            "Help": "To Show One Note Completely",
            "Input": {"<Num>": "Note Number From The List"}
        },
        "{CMD}NotePin <Num>": {
            "Help": "To Pin Or Unpin A Note ( Pinned Notes Stay At The Top )",
            "Input": {"<Num>": "Note Number From The List"}
        },
        "{CMD}NoteDel <Num>": {
            "Help": "To Delete A Note",
            "Input": {"<Num>": "Note Number From The List"}
        },
        "{CMD}NoteClear": {
            "Help": "To Delete All Notes"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

KEY = "SELF_NOTES"
ZONE = "Asia/Tehran"
LIMIT = 4000


def order(notes):
    return sorted(notes, key=lambda n: (not n.get("pin"), -n.get("time", 0)))


def stamp(ts):
    return datetime.fromtimestamp(ts, ZoneInfo(ZONE)).strftime("%Y/%m/%d %H:%M")


def pick(event, notes):
    number = int(event.pattern_match.group(1))
    items = order(notes)
    if number < 1 or number > len(items):
        return None, items
    return items[number - 1], items


@client.Command(command=r"NoteAdd(?: ([\s\S]+))?")
async def noteadd(event):
    text = (event.pattern_match.group(1) or "").strip()
    if not text and event.reply_message:
        text = (event.reply_message.text or event.reply_message.caption or "").strip()
    if not text:
        return await event.edit(hbold("❌ Write The Note Text Or Reply To A Text Message."), parse_mode="html")
    notes = event.client.DB.get_key(KEY) or []
    nid = max([n["id"] for n in notes] + [0]) + 1
    notes.append({"id": nid, "text": text[:LIMIT], "time": int(time.time()), "pin": False})
    event.client.DB.set_key(KEY, notes)
    await event.edit(hbold(f"📝 Note Saved. Total Notes: {len(notes)}"), parse_mode="html")


@client.Command(command=r"Notes(?: (.+))?")
async def notes_list(event):
    word = (event.pattern_match.group(1) or "").strip().lower()
    items = order(event.client.DB.get_key(KEY) or [])
    if not items:
        return await event.edit(hbold("📭 There Are No Notes Yet. Add One With NoteAdd."), parse_mode="html")
    lines = ["📒 NOTES" + (f" · {word}" if word else ""), ""]
    found = 0
    for index, note in enumerate(items, 1):
        if word and word not in note["text"].lower():
            continue
        found += 1
        first = note["text"].replace("\n", " ")
        first = first[:60] + ("..." if len(first) > 60 else "")
        lines.append(f"{index}. {'📌 ' if note.get('pin') else ''}{first}")
    if not found:
        return await event.edit(hbold("🔎 No Note Contains That Word."), parse_mode="html")
    await event.edit(hbold("\n".join(lines)[:4000]), parse_mode="html")


@client.Command(command=r"Note (\d+)")
async def note_show(event):
    note, items = pick(event, event.client.DB.get_key(KEY) or [])
    if not note:
        return await event.edit(hbold(f"❌ Note Not Found. You Have {len(items)} Notes."), parse_mode="html")
    pin = "📌 " if note.get("pin") else ""
    await event.edit(hbold(f"{pin}📝 NOTE · {stamp(note['time'])}\n\n{note['text']}"), parse_mode="html")


@client.Command(command=r"NotePin (\d+)")
async def note_pin(event):
    notes = event.client.DB.get_key(KEY) or []
    note, items = pick(event, notes)
    if not note:
        return await event.edit(hbold(f"❌ Note Not Found. You Have {len(items)} Notes."), parse_mode="html")
    note["pin"] = not note.get("pin")
    event.client.DB.set_key(KEY, notes)
    await event.edit(hbold("📌 Note Pinned." if note["pin"] else "📍 Note Unpinned."), parse_mode="html")


@client.Command(command=r"NoteDel (\d+)")
async def note_del(event):
    notes = event.client.DB.get_key(KEY) or []
    note, items = pick(event, notes)
    if not note:
        return await event.edit(hbold(f"❌ Note Not Found. You Have {len(items)} Notes."), parse_mode="html")
    notes.remove(note)
    event.client.DB.set_key(KEY, notes)
    await event.edit(hbold(f"🗑 Note Deleted. {len(notes)} Notes Left."), parse_mode="html")


@client.Command(command=r"NoteClear")
async def note_clear(event):
    count = len(event.client.DB.get_key(KEY) or [])
    event.client.DB.set_key(KEY, [])
    await event.edit(hbold(f"🗑 {count} Notes Deleted."), parse_mode="html")
