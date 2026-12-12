import re
import unicodedata
from collections import Counter
from TNTSelf import client
from TNTSelf.functions.i18n import get_language

__NAME__ = "Text Studio"
__INFO__ = {"Help": "Analyze, clean and transform text.", "Help_fa": "تحلیل، پاک‌سازی و تبدیل متن.",
"Commands": {
"{CMD}TextInfo [Text]": {"Help": "Show detailed text statistics.", "Help_fa": "نمایش آمار دقیق متن."},
"{CMD}TextClean": {"Help": "Remove invisible characters and normalize whitespace from replied text.", "Help_fa": "حذف کاراکترهای نامرئی و مرتب‌سازی فاصله‌ها."},
"{CMD}TextReverse": {"Help": "Reverse replied text.", "Help_fa": "معکوس‌کردن متن پیام."},
"{CMD}TextSort": {"Help": "Sort lines from a replied text.", "Help_fa": "مرتب‌سازی خطوط متن."}}}
client.HELP.update({__NAME__: __INFO__})

def _lang(event):
    return get_language("self", account_db=event.client.DB, global_db=client.DB)

def _text(event):
    try:
        argument = (event.pattern_match.group(1) or "").strip()
    except (IndexError, AttributeError):
        argument = ""
    if argument:
        return argument
    reply = getattr(event, "reply_message", None)
    return (getattr(reply, "raw_text", None) or getattr(reply, "message", None) or "").strip()

def _out(event, fa, en):
    return fa if _lang(event) == "fa" else en

@client.Command(command=r"TextInfo(?:\s+(.+))?")
async def text_info(event):
    value = _text(event)
    if not value:
        return await event.edit(_out(event, "روی یک پیام متنی ریپلای کن یا متن بده.", "Reply to a text message or pass text after the command."))
    words = re.findall(r"\S+", value, flags=re.UNICODE)
    tokens = re.findall(r"[\w’'-]+", value, flags=re.UNICODE)
    unique = len({word.casefold() for word in tokens})
    top = Counter(word.casefold() for word in tokens if len(word) > 2).most_common(5)
    reading = max(1, round(len(tokens) / 200)) if tokens else 0
    if _lang(event) == "fa":
        lines = ["📊 **آمار متن**", "🔤 کاراکتر: " + str(len(value)), "🧩 بدون فاصله: " + str(len(re.sub(r"\s", "", value))), "📝 کلمه: " + str(len(words)), "🔁 کلمه یکتا: " + str(unique), "📄 خط: " + str(len(value.splitlines())), "💾 حجم UTF-8: " + str(len(value.encode("utf-8"))) + " bytes", "⏱ زمان خواندن: " + str(reading) + " دقیقه"]
        if top: lines.append("🔥 پرتکرارترین: " + "، ".join(f"{word} ({count})" for word, count in top))
    else:
        lines = ["📊 **TEXT ANALYTICS**", "🔤 Characters: " + str(len(value)), "🧩 Without spaces: " + str(len(re.sub(r"\s", "", value))), "📝 Words: " + str(len(words)), "🔁 Unique words: " + str(unique), "📄 Lines: " + str(len(value.splitlines())), "💾 UTF-8 size: " + str(len(value.encode("utf-8"))) + " bytes", "⏱ Reading time: " + str(reading) + " min"]
        if top: lines.append("🔥 Top words: " + ", ".join(f"{word} ({count})" for word, count in top))
    await event.edit("\n".join(lines))

@client.Command(command="TextClean")
async def text_clean(event):
    value = _text(event)
    if not value: return await event.edit(_out(event, "روی متن ریپلای کن.", "Reply to a text message."))
    value = "".join(ch for ch in value if unicodedata.category(ch) not in {"Cf", "Cc"} or ch in "\n\t")
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\n{3,}", "\n\n", value).strip()
    await event.edit(value[:3900] or _out(event, "متن خالی شد.", "Text is empty after cleaning."))

@client.Command(command="TextReverse")
async def text_reverse(event):
    value = _text(event)
    if not value: return await event.edit(_out(event, "روی متن ریپلای کن.", "Reply to a text message."))
    await event.edit(value[::-1][:3900])

@client.Command(command="TextSort")
async def text_sort(event):
    value = _text(event)
    if not value: return await event.edit(_out(event, "روی متن چندخطی ریپلای کن.", "Reply to a multi-line text."))
    lines = [line for line in value.splitlines() if line.strip()]
    await event.edit("\n".join(sorted(lines, key=str.casefold))[:3900] or _out(event, "خطی وجود ندارد.", "No lines to sort."))
