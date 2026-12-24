import re

from TNTSelf import client
from TNTSelf.theme import Raw

__NAME__ = "Auto Translate"
__INFO__ = {
    "Help": "Automatically Translate Every Message You Send (And Edit It In Place).",
    "Commands": {
        "{CMD}AutoTr <On-Off>": {"Help": "Turn Auto Translate On / Off."},
        "{CMD}SetTrLang <Lang>": {"Help": "Target Language (Code Or Name), e.g. SetTrLang En  |  SetTrLang Persian"},
        "{CMD}AutoTrStyle <Replace-Both>": {"Help": "Replace: Only The Translation. Both: Translation + Your Original Text As A Quote."},
        "{CMD}AutoTrChat <On-Off>": {"Help": "Enable / Disable Auto Translate Only In THIS Chat (A Per-chat Ignore List)."},
        "{CMD}AutoTrStatus": {"Help": "Show Mode, Language, Style And The Ignored Chats."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "change": "**{STR} The Auto Translate Mode Has Been {}!**",
    "notlang": "**{STR} The Language** ( `{}` ) **Is Not Available!**",
    "setlang": "**{STR} The Auto Translate Language Was Set To** ( `{}` )",
}

_SKIP = re.compile(r"^[\W\d_]*$", re.UNICODE)  # only symbols / digits / emoji
_URL = re.compile(r"^\s*(https?://\S+|www\.\S+)\s*$", re.I)


def _db(event):
    return event.client.DB


def _ignored(event):
    value = _db(event).get_key("AUTOTR_IGNORE")
    return list(value) if isinstance(value, (list, tuple, set)) else []


@client.Command(command="AutoTr (On|Off)")
async def settrauto(event):
    await event.edit(client.STRINGS["wait"])
    change = event.pattern_match.group(1).upper()
    _db(event).set_key("AUTOTR_MODE", change)
    showchange = client.STRINGS["On"] if change == "ON" else client.STRINGS["Off"]
    await event.edit(client.getstrings(STRINGS)["change"].format(showchange))


@client.Command(command="SetTrLang (.*)")
async def settrlang(event):
    await event.edit(client.STRINGS["wait"])
    raw = event.pattern_match.group(1).strip()
    lang = client.functions.tr_resolve_lang(raw, client.functions.TRLANGS)
    if not lang:
        return await event.edit(client.getstrings(STRINGS)["notlang"].format(raw))
    _db(event).set_key("AUTOTR_LANG", lang)
    await event.edit(client.getstrings(STRINGS)["setlang"].format(lang))


@client.Command(command=r"AutoTrStyle (Replace|Both)")
async def settrstyle(event):
    style = event.pattern_match.group(1).upper()
    _db(event).set_key("AUTOTR_STYLE", style)
    await event.edit(f"**֍ {client.STRINGS.get('Start', '•')} Auto Translate Style:** `{style.title()}`")


@client.Command(command=r"AutoTrChat (On|Off)")
async def settrchat(event):
    on = event.pattern_match.group(1).upper() == "ON"
    ignored = [c for c in _ignored(event) if c != event.chat_id]
    if not on:
        ignored.append(event.chat_id)
    _db(event).set_key("AUTOTR_IGNORE", ignored)
    await event.edit("**֍ Auto Translate In This Chat:** " + ("`ON`" if on else "`OFF`"))


@client.Command(command="AutoTrStatus")
async def trstatus(event):
    db = _db(event)
    ignored = _ignored(event)
    lang = db.get_key("AUTOTR_LANG") or "fa"
    text = (f"**֍ Auto Translate**\n\n**֍ Mode:** `{db.get_key('AUTOTR_MODE') or 'OFF'}`\n"
            f"**Language:** `{lang}` ({client.functions.TRLANGS.get(lang, '?').title()})\n"
            f"**Style:** `{(db.get_key('AUTOTR_STYLE') or 'REPLACE').title()}`\n"
            f"**This Chat:** `{'OFF' if event.chat_id in ignored else 'ON'}`\n"
            f"**Ignored Chats:** `{len(ignored)}`")
    await event.edit(text)


@client.Command(allowedits=False, checkCmd=True)
async def autotr(event):
    text = event.text
    if not text or (_db(event).get_key("AUTOTR_MODE") or "OFF") != "ON":
        return
    if event.chat_id in _ignored(event) or _SKIP.match(text) or _URL.match(text) or len(text) > 3500:
        return
    target = _db(event).get_key("AUTOTR_LANG") or "fa"
    try:
        out, detected = await client.functions.tr_translate(text, target)
    except Exception:
        return
    if not out or out.strip() == text.strip() or str(detected).lower() == target.lower():
        return
    if (_db(event).get_key("AUTOTR_STYLE") or "REPLACE") == "BOTH":
        quoted = "\n".join("> " + line for line in text.split("\n"))
        out = out + "\n\n" + quoted
    try:
        await event.edit(Raw(out))
    except Exception:
        pass
