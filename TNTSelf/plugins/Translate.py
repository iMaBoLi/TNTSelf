import os
import re
import tempfile

from TNTSelf import client
from TNTSelf.theme import Raw

__NAME__ = "Translate"
__INFO__ = {
    "Help": "Translate Texts Between 100+ Languages (No Key Needed): Replied Messages, Typed Texts, Several Languages At Once, Language Detection And Round-trip Check.",
    "Commands": {
        "{CMD}TR <Lang> [Text]": {"Help": "Translate The Replied Message (Or The Typed Text) Into A Language Code/Name, e.g. TR Fa  |  TR Persian Hello. Use `en>fa` To Force The Source Language."},
        "{CMD}TR <Lang1,Lang2,...> [Text]": {"Help": "Translate Into Several Languages At Once, e.g. TR Fa,Ar,Tr"},
        "{CMD}TRDetect [Text]": {"Help": "Detect The Language Of The Replied / Typed Text."},
        "{CMD}TRBack <Lang> [Text]": {"Help": "Translate And Translate Back To The Original Language (Quality Check)."},
        "{CMD}TRSend <Lang> [Text]": {"Help": "Translate And Send The Result As A NEW Message (The Replied Message Stays Untouched)."},
        "{CMD}TRLangs [Search]": {"Help": "Send The Complete Supported Language List, Or Search In It."},
    },
}
client.HELP.update({__NAME__: __INFO__})

MAX_LEN = 12000


def _name(code):
    return client.functions.TRLANGS.get(code, code).title()


async def _source_text(event, typed):
    """Typed text wins; otherwise the replied message's text / caption."""
    if typed and typed.strip():
        return typed.strip()
    reply = event.reply_message
    if reply:
        return (reply.raw_text or "").strip()
    return ""


def _parse(arg):
    """'fa,ar rest' / 'en>fa rest' -> (source, [targets], rest) or None if the first token is no language."""
    langs = client.functions.TRLANGS
    first, _, rest = (arg or "").strip().partition(" ")
    source = "auto"
    if ">" in first:
        left, _, first = first.partition(">")
        source = client.functions.tr_resolve_lang(left, langs)
        if not source:
            return None
    targets = []
    for token in first.split(","):
        code = client.functions.tr_resolve_lang(token, langs)
        if not code:
            return None
        if code not in targets:
            targets.append(code)
    return (source, targets[:6], rest) if targets else None


async def _run(event, arg, back=False, send=False):
    parsed = _parse(arg or "en")
    if not parsed:
        return await event.edit("**֍ Unsupported Language.** Use A Code Or Name (See `TRLangs`).")
    source, targets, rest = parsed
    text = await _source_text(event, rest)
    if not text:
        return await event.edit("**֍ Reply To A Text Message Or Type The Text After The Language.**")
    if len(text) > MAX_LEN:
        return await event.edit("**֍ Text Is Too Long.**")
    await event.edit(client.STRINGS["wait"])
    lines, detected = [], None
    try:
        for code in targets:
            out, det = await client.functions.tr_translate(text, code, source)
            detected = detected or det
            row = f"**֍ {_name(code)}** (`{code}`)\n{out}"
            if back and det and det != "auto":
                again, _ = await client.functions.tr_translate(out, det, code)
                row += f"\n\n**֍ Back → {_name(det)}**\n{again}"
            lines.append(row)
    except Exception as exc:
        return await event.edit("**֍ Translation Failed:** `" + str(exc)[:180] + "`")
    head = f"**֍ {_name(detected)}**" + (" → " + ", ".join(f"`{c}`" for c in targets)) + "\n\n" if len(targets) > 1 or back else ""
    result = (head + "\n\n".join(lines))[:4000]
    if send and event.reply_message:
        await event.client.send_message(event.chat_id, Raw(result), reply_to=event.reply_message.id)
        return await event.delete()
    await event.edit(result)


@client.Command(command=r"TR(?:\s+(.+))?", limitCmd=8)
async def translate_text(event):
    await _run(event, event.pattern_match.group(1))


@client.Command(command=r"TRBack(?:\s+(.+))?", limitCmd=8)
async def translate_back(event):
    await _run(event, event.pattern_match.group(1), back=True)


@client.Command(command=r"TRSend(?:\s+(.+))?", limitCmd=8)
async def translate_send(event):
    await _run(event, event.pattern_match.group(1), send=True)


@client.Command(command=r"TRDetect(?:\s+(.+))?", limitCmd=8)
async def translate_detect(event):
    text = await _source_text(event, event.pattern_match.group(1))
    if not text:
        return await event.edit("**֍ Reply To A Text Message Or Type A Text.**")
    await event.edit(client.STRINGS["wait"])
    try:
        code = await client.functions.tr_detect(text)
    except Exception as exc:
        return await event.edit("**֍ Detection Failed:** `" + str(exc)[:180] + "`")
    await event.edit(f"**֍ Detected Language:** {_name(code)} (`{code}`)")


@client.Command(command=r"TRLangs(?:\s+(.+))?")
async def translate_languages(event):
    langs = client.functions.TRLANGS
    query = (event.pattern_match.group(1) or "").strip().lower()
    items = sorted((k, v) for k, v in langs.items() if not query or query in k.lower() or query in str(v).lower())
    if not items:
        return await event.edit("**֍ No Language Matched.**")
    if query:
        return await event.edit("**֍ Languages:**\n\n" + "\n".join(f"`{k}` — {v.title()}" for k, v in items[:60]))
    path = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as stream:
            stream.write("\n".join(f"{v.title()} -> {k}" for k, v in items))
            path = stream.name
        await event.client.send_file(event.chat_id, path, caption="**֍ Supported Languages**")
        await event.delete()
    finally:
        if path and os.path.isfile(path):
            os.remove(path)
