import asyncio
import os
import tempfile
from deep_translator import GoogleTranslator
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Translate"
__INFO__ = {"Help": "Translate replied text and export the supported language list.", "Help_fa": "ترجمه متن انتخاب‌شده و دریافت فهرست زبان‌های پشتیبانی‌شده.", "Commands": {"{CMD}TR <Lang>": {"Help": "Translate a replied text into a language code.", "Help_fa": "ترجمه پیام ریپلای‌شده به زبان دلخواه."}, "{CMD}TRLangs": {"Help": "Send the complete supported language list.", "Help_fa": "ارسال فهرست زبان‌های پشتیبانی‌شده."}}}
client.HELP.update({__NAME__: __INFO__})

def _translate(value, language):
    return GoogleTranslator(source="auto", target=language).translate(value)

@client.Command(command=r"TR(?:\s+(\w+))?", limitCmd=8)
async def translate_text(event):
    reply = event.reply_message
    fa = get_language("self", account_db=event.client.DB, global_db=client.DB) == "fa"
    if not reply or not (reply.raw_text or ""):
        return await event.edit("روی یک پیام متنی ریپلای کن." if fa else "Reply to a text message.")
    language = (event.pattern_match.group(1) or "en").lower()
    if language not in client.functions.TRLANGS:
        return await event.edit("کد زبان پشتیبانی نمی‌شود." if fa else "Unsupported language code.")
    value = reply.raw_text
    if len(value) > 4500: return await event.edit("متن بیش از حد طولانی است." if fa else "Text is too long.")
    await event.edit(client.STRINGS["wait"])
    try:
        translated = await asyncio.to_thread(_translate, value, language)
        label = client.functions.TRLANGS[language].title()
        await event.edit(("🌐 ترجمه به " if fa else "🌐 Translated to ") + label + ":\n\n" + translated[:3900])
    except Exception as exc:
        await event.edit(("❌ ترجمه ناموفق بود: " if fa else "❌ Translation failed: ") + str(exc)[:180])

@client.Command(command="TRLangs")
async def translate_languages(event):
    data = "\n".join(f"{client.functions.TRLANGS[key].title()} -> {key}" for key in sorted(client.functions.TRLANGS))
    path = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as stream:
            stream.write(data); path = stream.name
        fa = get_language("self", account_db=event.client.DB, global_db=client.DB) == "fa"
        await event.client.send_file(event.chat_id, path, caption="📚 فهرست زبان‌ها" if fa else "📚 Supported languages")
        await event.delete()
    finally:
        if path and os.path.isfile(path): os.remove(path)
