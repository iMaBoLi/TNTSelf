import asyncio
import os
import tempfile
from deep_translator import GoogleTranslator
from TNTSelf import client

__NAME__ = "Translate"
__INFO__ = {"Help": "Translate replied text and export the supported language list.", "Commands": {"{CMD}TR <Lang>": {"Help": "Translate a replied text into a language code."}, "{CMD}TRLangs": {"Help": "Send the complete supported language list."}}}
client.HELP.update({__NAME__: __INFO__})

def _translate(value, language):
    return GoogleTranslator(source="auto", target=language).translate(value)

@client.Command(command=r"TR(?:\s+(\w+))?", limitCmd=8)
async def translate_text(event):
    reply = event.reply_message
    if not reply or not reply.raw_text:
        return await event.edit("Reply to a text message.")
    language = (event.pattern_match.group(1) or "en").lower()
    if language not in client.functions.TRLANGS:
        return await event.edit("Unsupported language code.")
    value = reply.raw_text
    if len(value) > 4500: return await event.edit("Text is too long.")
    await event.edit(client.STRINGS["wait"])
    try:
        translated = await asyncio.to_thread(_translate, value, language)
        label = client.functions.TRLANGS[language].title()
        await event.edit("🌐 Translated to " + label + ":\n\n" + (translated or "")[:3900], parse_mode="")
    except Exception as exc:
        await event.edit("❌ Translation failed: " + str(exc)[:180], parse_mode="")

@client.Command(command="TRLangs")
async def translate_languages(event):
    data = "\n".join(f"{client.functions.TRLANGS[key].title()} -> {key}" for key in sorted(client.functions.TRLANGS))
    path = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as stream:
            stream.write(data); path = stream.name
        await event.client.send_file(event.chat_id, path, caption="📚 Supported languages")
        await event.delete()
    finally:
        if path and os.path.isfile(path): os.remove(path)
