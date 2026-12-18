import os
import re
import tempfile

from TNTSelf import client

__NAME__ = "Translate"
__INFO__ = {
    "Help": "Translate texts between 100+ languages (no key needed): replied messages, typed texts, several languages at once, language detection and round-trip check.",
    "Commands": {
        "{CMD}TR <Lang> [Text]": {"Help": "Translate the replied message (or the typed text) into a language code/name, e.g. TR fa  |  TR persian Hello. Use `en>fa` to force the source language."},
        "{CMD}TR <Lang1,Lang2,...> [Text]": {"Help": "Translate into several languages at once, e.g. TR fa,ar,tr"},
        "{CMD}TRDetect [Text]": {"Help": "Detect the language of the replied / typed text."},
        "{CMD}TRBack <Lang> [Text]": {"Help": "Translate and translate back to the original language (quality check)."},
        "{CMD}TRSend <Lang> [Text]": {"Help": "Translate and send the result as a NEW message (the replied message stays untouched)."},
        "{CMD}TRLangs [Search]": {"Help": "Send the complete supported language list, or search in it."},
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
        return await event.edit("⚠️ **Unsupported language.** Use a code or name (see `TRLangs`).")
    source, targets, rest = parsed
    text = await _source_text(event, rest)
    if not text:
        return await event.edit("⚠️ **Reply to a text message or type the text after the language.**")
    if len(text) > MAX_LEN:
        return await event.edit("⚠️ **Text is too long.**")
    await event.edit(client.STRINGS["wait"])
    lines, detected = [], None
    try:
        for code in targets:
            out, det = await client.functions.tr_translate(text, code, source)
            detected = detected or det
            row = f"🌐 **{_name(code)}** (`{code}`)\n{out}"
            if back and det and det != "auto":
                again, _ = await client.functions.tr_translate(out, det, code)
                row += f"\n\n🔁 **Back → {_name(det)}**\n{again}"
            lines.append(row)
    except Exception as exc:
        return await event.edit("❌ **Translation failed:** `" + str(exc)[:180] + "`")
    head = f"🔎 **{_name(detected)}**" + (" → " + ", ".join(f"`{c}`" for c in targets)) + "\n\n" if len(targets) > 1 or back else ""
    result = (head + "\n\n".join(lines))[:4000]
    if send and event.reply_message:
        await event.client.send_message(event.chat_id, result, reply_to=event.reply_message.id)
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
        return await event.edit("⚠️ **Reply to a text message or type a text.**")
    await event.edit(client.STRINGS["wait"])
    try:
        code = await client.functions.tr_detect(text)
    except Exception as exc:
        return await event.edit("❌ **Detection failed:** `" + str(exc)[:180] + "`")
    await event.edit(f"🔎 **Detected language:** {_name(code)} (`{code}`)")


@client.Command(command=r"TRLangs(?:\s+(.+))?")
async def translate_languages(event):
    langs = client.functions.TRLANGS
    query = (event.pattern_match.group(1) or "").strip().lower()
    items = sorted((k, v) for k, v in langs.items() if not query or query in k.lower() or query in str(v).lower())
    if not items:
        return await event.edit("⚠️ **No language matched.**")
    if query:
        return await event.edit("📚 **Languages:**\n\n" + "\n".join(f"`{k}` — {v.title()}" for k, v in items[:60]))
    path = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as stream:
            stream.write("\n".join(f"{v.title()} -> {k}" for k, v in items))
            path = stream.name
        await event.client.send_file(event.chat_id, path, caption="📚 Supported languages")
        await event.delete()
    finally:
        if path and os.path.isfile(path):
            os.remove(path)
