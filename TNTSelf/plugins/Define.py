import asyncio
from urllib.parse import quote

import requests
from TNTSelf.functions import httpclient

from TNTSelf import client
from TNTSelf.functions.strings import hbold

__NAME__ = "Define"
__INFO__ = {
    "Help": "To Get The Meaning, Pronunciation, Examples And Synonyms Of An English Word!",
    "Commands": {
        "{CMD}Define <Word>": {
            "Help": "To Get Definitions Of An English Word",
            "Input": {"<Word>": "English Word"},
            "Reply": ["Text"]
        },
        "{CMD}Synonyms <Word>": {
            "Help": "To Get Synonyms And Antonyms Of An English Word",
            "Input": {"<Word>": "English Word"},
            "Reply": ["Text"]
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

HEADERS = {"User-Agent": "TNTSelf/1.15"}


def fetch(word):
    response = httpclient.cached_get("https://api.dictionaryapi.dev/api/v2/entries/en/" + quote(word), ttl=3600, headers=HEADERS, timeout=(8, 15))
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json()


def word_of(event):
    word = event.pattern_match.group(1)
    if not word and event.reply_message:
        word = (event.reply_message.text or "").strip()
    word = (word or "").strip().split("\n")[0]
    return word if word and len(word) <= 60 else None


@client.Command(command=r"Define(?: (.+))?", limitCmd=20)
async def define(event):
    word = word_of(event)
    if not word:
        return await event.edit(hbold("❌ Write An English Word Or Reply To One."), parse_mode="html")
    await event.edit(client.STRINGS["wait"])
    try:
        data = await asyncio.to_thread(fetch, word)
        if not data:
            return await event.edit(hbold(f"❌ No Definition Found For {word}."), parse_mode="html")
        entry = data[0]
        phonetic = entry.get("phonetic") or next((p.get("text") for p in entry.get("phonetics", []) if p.get("text")), "")
        lines = [f"📖 {entry['word']}  {phonetic}".rstrip(), ""]
        for meaning in entry.get("meanings", [])[:4]:
            lines.append(f"▪️ {meaning['partOfSpeech']}")
            for number, item in enumerate(meaning.get("definitions", [])[:2], 1):
                lines.append(f"  {number}. {item['definition']}")
                if item.get("example"):
                    lines.append(f"     e.g. {item['example']}")
            lines.append("")
        audio = next((p.get("audio") for p in entry.get("phonetics", []) if p.get("audio")), None)
        if audio:
            lines.append(f"🔊 {audio}")
        await event.edit("\n".join(lines).strip()[:4000], parse_mode="", link_preview=False)
    except Exception as exc:
        await event.edit(hbold("֍ Dictionary Is Unavailable: " + str(exc)[:150]), parse_mode="html")


@client.Command(command=r"Synonyms(?: (.+))?", limitCmd=20)
async def synonyms(event):
    word = word_of(event)
    if not word:
        return await event.edit(hbold("❌ Write An English Word Or Reply To One."), parse_mode="html")
    await event.edit(client.STRINGS["wait"])
    try:
        data = await asyncio.to_thread(fetch, word)
        if not data:
            return await event.edit(hbold(f"❌ No Entry Found For {word}."), parse_mode="html")
        syn, ant = [], []
        for entry in data:
            for meaning in entry.get("meanings", []):
                syn += meaning.get("synonyms", [])
                ant += meaning.get("antonyms", [])
                for item in meaning.get("definitions", []):
                    syn += item.get("synonyms", [])
                    ant += item.get("antonyms", [])
        syn, ant = list(dict.fromkeys(syn))[:25], list(dict.fromkeys(ant))[:25]
        if not syn and not ant:
            return await event.edit(hbold(f"📭 No Synonyms Or Antonyms Listed For {word}."), parse_mode="html")
        lines = [f"🔁 {word}", ""]
        if syn:
            lines.append("֍ Synonyms: " + ", ".join(syn))
        if ant:
            lines.append("֍ Antonyms: " + ", ".join(ant))
        await event.edit("\n".join(lines)[:4000], parse_mode="")
    except Exception as exc:
        await event.edit(hbold("֍ Dictionary Is Unavailable: " + str(exc)[:150]), parse_mode="html")
