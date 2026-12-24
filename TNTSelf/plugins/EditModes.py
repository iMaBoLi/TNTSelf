import random

from TNTSelf import client
from TNTSelf.theme import Raw

__NAME__ = "Edit Modes"
__INFO__ = {
    "Help": "Automatically Restyle Every Text You Send (Bold, Mono, Small Caps, Bubble, Wide, Flip, ...).",
    "Commands": {
        "{CMD}E<Mode> <On-Off>": {
            "Help": "Turn An Edit Mode On / Off.",
            "Input": {"<Mode>": "Edit Mode"},
            "Vars": client.functions.EDITS,
        },
        "{CMD}EModes": {"Help": "List All Edit Modes And Show The Active One."},
        "{CMD}EPreview <Text>": {"Help": "Preview Your Text In Every Edit Mode (Or Reply To A Text)."},
        "{CMD}EChat <On-Off>": {"Help": "Enable / Disable Edit Modes Only In THIS Chat."},
        "{CMD}EOnce <Mode> <Text>": {"Help": "Style One Message Only, Without Changing The Active Mode."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "editmode": "**{STR} The Edit Mode** ( `{}` ) **Has Been {}!**",
}

WRAPS = ["Bold", "Mono", "Italic", "Underline", "Strike", "Spoiler", "Pre", "Quote"]
_SMALL = dict(zip("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ"))
_BUBBLE = {**{chr(97 + i): chr(0x24D0 + i) for i in range(26)}, **{chr(65 + i): chr(0x24B6 + i) for i in range(26)},
           **{str(i): chr(0x2460 + i - 1) for i in range(1, 10)}, "0": "⓪"}
_FLIP = dict(zip("abcdefghijklmnopqrstuvwxyz?!.,'()[]&_", "ɐqɔpǝɟƃɥᴉɾʞlɯuodbɹsʇnʌʍxʎz¿¡˙'‘)(][⅋‾"))
PATTERN = "|".join(client.functions.EDITS)


def _wide(text):
    return "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else ("\u3000" if c == " " else c) for c in text)


def _title(text):
    return " ".join(word[:1].upper() + word[1:].lower() for word in text.split(" "))


TRANSFORMS = {
    "Reverse": lambda t: t[::-1],
    "Upper": str.upper,
    "Lower": str.lower,
    "Title": _title,
    "SmallCaps": lambda t: "".join(_SMALL.get(c, _SMALL.get(c.lower(), c)) for c in t),
    "Bubble": lambda t: "".join(_BUBBLE.get(c, c) for c in t),
    "Wide": _wide,
    "Flip": lambda t: "".join(_FLIP.get(c.lower(), c) for c in reversed(t)),
    "Spaced": lambda t: " ".join(t.replace(" ", "   ")),
    "Dotted": lambda t: "·".join(t),
}


def style_text(mode, text, event=None):
    """Return the styled text for a mode (or None when the mode is unknown)."""
    if mode == "Random":
        mode = random.choice([m for m in client.functions.EDITS if m != "Random" and (event is not None or m != "Mention")])
    if mode in WRAPS:
        if mode == "Quote":
            return "\n".join(f"> {line}" for line in text.split("\n"))
        marker = client.functions.EDITS[mode]
        return marker + text + marker
    if mode in TRANSFORMS:
        return TRANSFORMS[mode](text)
    if mode == "Hashtag":
        return "#" + text.replace(" ", "_").replace("\n", "_")
    if mode == "Mention" and event is not None:
        if event.is_reply:
            userid = event.reply_message.sender_id
        elif event.is_private:
            userid = event.chat_id
        else:
            userid = event.sender_id
        return f"[{text}](tg://user?id={userid})"
    if mode == "Mix":
        out = ""
        for word in text.split(" "):
            marker = client.functions.EDITS[random.choice(["Bold", "Mono", "Italic", "Underline", "Strike", "Spoiler"])]
            out += f"{marker}{word}{marker} "
        return out
    return None


def _ignored(event):
    value = event.client.DB.get_key("EDITMODE_IGNORE")
    return list(value) if isinstance(value, (list, tuple, set)) else []


@client.Command(command=f"E({PATTERN}) (On|Off)")
async def editmodechanger(event):
    await event.edit(client.STRINGS["wait"])
    editmode = event.pattern_match.group(1).title()
    for key in client.functions.EDITS:  # keep CamelCase names such as SmallCaps
        if key.lower() == editmode.lower():
            editmode = key
    change = event.pattern_match.group(2).upper()
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    getMode = event.client.DB.get_key("EDIT_MODE")
    if change == "ON":
        event.client.DB.set_key("EDIT_MODE", editmode)
    elif getMode == editmode:
        event.client.DB.set_key("EDIT_MODE", None)
    await event.edit(client.getstrings(STRINGS)["editmode"].format(editmode, showchange))


@client.Command(command="EModes")
async def listmodes(event):
    active = event.client.DB.get_key("EDIT_MODE") or "None"
    text = f"**֍ Edit Modes** — Active: `{active}`\n\n"
    sample = "Hello 123"
    for mode in client.functions.EDITS:
        preview = style_text(mode, sample, None) if mode not in ("Mention", "Random") else ""
        text += f"• `{client.CMD}E{mode} On`" + (f"  →  {preview}" if preview else "") + "\n"
    await event.edit(text[:4000])


@client.Command(command=r"EPreview(?:\s+(.+))?")
async def previewmodes(event):
    text = (event.pattern_match.group(1) or "").strip()
    if not text and event.reply_message:
        text = (event.reply_message.raw_text or "").strip()
    if not text:
        return await event.edit("**֍ Type A Text Or Reply To One.**")
    text = text[:200]
    lines = [f"**֍ Preview:** `{text}`\n"]
    for mode in client.functions.EDITS:
        if mode in ("Random", "Mention", "Mix", "Quote"):
            continue
        lines.append(f"**֍ {mode}:** {style_text(mode, text, None)}")
    await event.edit("\n".join(lines)[:4000])


@client.Command(command=r"EChat (On|Off)")
async def chatswitch(event):
    on = event.pattern_match.group(1).upper() == "ON"
    ignored = [c for c in _ignored(event) if c != event.chat_id]
    if not on:
        ignored.append(event.chat_id)
    event.client.DB.set_key("EDITMODE_IGNORE", ignored)
    await event.edit("**֍ Edit Modes In This Chat:** " + ("`ON`" if on else "`OFF`"))


@client.Command(command=rf"EOnce ({PATTERN}) (.+)")
async def editonce(event):
    mode = event.pattern_match.group(1)
    mode = next((k for k in client.functions.EDITS if k.lower() == mode.lower()), mode)
    styled = style_text(mode, event.pattern_match.group(2), event)
    if styled is None:
        return await event.edit("**֍ Unknown Mode.**")
    await event.edit(Raw(styled))


@client.Command(allowedits=False, checkCmd=True)
async def editmodes(event):
    if not event.raw_text or event.chat_id in _ignored(event):
        return
    editmode = event.client.DB.get_key("EDIT_MODE") or ""
    if not editmode:
        return
    styled = style_text(editmode, event.raw_text, event)
    if styled and styled != event.raw_text:
        try:
            await event.edit(Raw(styled))
        except Exception:
            pass
