import re
import unicodedata
from collections import Counter
from TNTSelf import client

__NAME__ = "Text Studio"
__INFO__ = {"Help": "Analyze, Clean And Transform Text.", 
"Commands": {
"{CMD}TextInfo [Text]": {"Help": "Show Detailed Text Statistics."},
"{CMD}TextClean": {"Help": "Remove Invisible Characters And Normalize Whitespace From Replied Text."},
"{CMD}TextReverse": {"Help": "Reverse Replied Text."},
"{CMD}TextSort": {"Help": "Sort Lines From A Replied Text."}}}
client.HELP.update({__NAME__: __INFO__})


def _text(event):
    try:
        argument = (event.pattern_match.group(1) or "").strip()
    except (IndexError, AttributeError):
        argument = ""
    if argument:
        return argument
    reply = getattr(event, "reply_message", None)
    return (getattr(reply, "raw_text", None) or getattr(reply, "message", None) or "").strip()


@client.Command(command=r"TextInfo(?:\s+(.+))?")
async def text_info(event):
    value = _text(event)
    if not value:
        return await event.edit("**֍ Reply To A Text Message Or Pass Text After The Command.**")
    words = re.findall(r"\S+", value, flags=re.UNICODE)
    tokens = re.findall(r"[\w’'-]+", value, flags=re.UNICODE)
    unique = len({word.casefold() for word in tokens})
    top = Counter(word.casefold() for word in tokens if len(word) > 2).most_common(5)
    reading = max(1, round(len(tokens) / 200)) if tokens else 0
    lines = ["**֍ TEXT ANALYTICS**", "**֍ Characters:** " + str(len(value)), "**֍ Without Spaces:** " + str(len(re.sub(r"\s", "", value))), "**֍ Words:** " + str(len(words)), "**֍ Unique Words:** " + str(unique), "**֍ Lines:** " + str(len(value.splitlines())), "**֍ UTF-8 Size:** " + str(len(value.encode("utf-8"))) + " bytes", "**֍ Reading Time:** " + str(reading) + " min"]
    if top: lines.append("**֍ Top Words:** " + ", ".join(f"{word} ({count})" for word, count in top))
    await event.edit("\n".join(lines))

@client.Command(command="TextClean")
async def text_clean(event):
    value = _text(event)
    if not value: return await event.edit("**֍ Reply To A Text Message.**")
    value = "".join(ch for ch in value if unicodedata.category(ch) not in {"Cf", "Cc"} or ch in "\n\t")
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\n{3,}", "\n\n", value).strip()
    await (event.edit(value[:3900], parse_mode="") if value else event.edit("**֍ Text Is Empty After Cleaning.**"))

@client.Command(command="TextReverse")
async def text_reverse(event):
    value = _text(event)
    if not value: return await event.edit("**֍ Reply To A Text Message.**")
    await event.edit(value[::-1][:3900], parse_mode="")

@client.Command(command="TextSort")
async def text_sort(event):
    value = _text(event)
    if not value: return await event.edit("**֍ Reply To A Multi-line Text.**")
    lines = [line for line in value.splitlines() if line.strip()]
    result = "\n".join(sorted(lines, key=str.casefold))[:3900]
    await (event.edit(result, parse_mode="") if result else event.edit("**֍ No Lines To Sort.**"))
