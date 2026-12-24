import base64
import binascii
import codecs
import html
from urllib.parse import quote, unquote

from TNTSelf import client
from TNTSelf.functions.strings import hbold

__NAME__ = "Encode"
__INFO__ = {
    "Help": "To Encode And Decode Text With Base64, Base32, Hex, Binary, URL, HTML, Morse, ROT13 And More!",
    "Commands": {
        "{CMD}Enc <Type> <Text>": {
            "Help": "To Encode A Text ( Or The Replied Message ) With The Chosen Type",
            "Input": {"<Type>": "B64, B32, Hex, Bin, Url, Html, Morse, Rot13, Rev, Caesar"},
            "Reply": ["Text"]
        },
        "{CMD}Dec <Type> <Text>": {
            "Help": "To Decode A Text ( Or The Replied Message ) With The Chosen Type",
            "Input": {"<Type>": "B64, B32, Hex, Bin, Url, Html, Morse, Rot13, Rev, Caesar"},
            "Reply": ["Text"]
        },
        "{CMD}EncTypes": {
            "Help": "To See All Encode Types"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

MORSE = {
    "a": ".-", "b": "-...", "c": "-.-.", "d": "-..", "e": ".", "f": "..-.", "g": "--.", "h": "....", "i": "..",
    "j": ".---", "k": "-.-", "l": ".-..", "m": "--", "n": "-.", "o": "---", "p": ".--.", "q": "--.-", "r": ".-.",
    "s": "...", "t": "-", "u": "..-", "v": "...-", "w": ".--", "x": "-..-", "y": "-.--", "z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-", "5": ".....", "6": "-....", "7": "--...",
    "8": "---..", "9": "----.", ".": ".-.-.-", ",": "--..--", "?": "..--..", "!": "-.-.--", "/": "-..-.",
    "@": ".--.-.", "-": "-....-", ":": "---...", "'": ".----.", "(": "-.--.", ")": "-.--.-",
}
UNMORSE = {v: k for k, v in MORSE.items()}
SHIFT = 3


def caesar(text, shift):
    out = []
    for ch in text:
        if "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 + shift) % 26 + 97))
        elif "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 + shift) % 26 + 65))
        else:
            out.append(ch)
    return "".join(out)


ENCODERS = {
    "b64": lambda t: base64.b64encode(t.encode()).decode(),
    "b32": lambda t: base64.b32encode(t.encode()).decode(),
    "hex": lambda t: t.encode().hex(" "),
    "bin": lambda t: " ".join(f"{b:08b}" for b in t.encode()),
    "url": lambda t: quote(t, safe=""),
    "html": lambda t: html.escape(t),
    "morse": lambda t: " ".join(MORSE.get(c, "?") if c != " " else "/" for c in t.lower()),
    "rot13": lambda t: codecs.encode(t, "rot13"),
    "rev": lambda t: t[::-1],
    "caesar": lambda t: caesar(t, SHIFT),
}
DECODERS = {
    "b64": lambda t: base64.b64decode(t.strip() + "=" * (-len(t.strip()) % 4)).decode(),
    "b32": lambda t: base64.b32decode(t.strip().upper() + "=" * (-len(t.strip()) % 8)).decode(),
    "hex": lambda t: bytes.fromhex(t.replace(" ", "")).decode(),
    "bin": lambda t: bytes(int(p, 2) for p in t.split()).decode(),
    "url": lambda t: unquote(t),
    "html": lambda t: html.unescape(t),
    "morse": lambda t: " ".join("".join(UNMORSE.get(c, "?") for c in w.split()) for w in t.strip().split("/")),
    "rot13": lambda t: codecs.decode(t, "rot13"),
    "rev": lambda t: t[::-1],
    "caesar": lambda t: caesar(t, -SHIFT),
}


async def run(event, table, verb):
    kind = event.pattern_match.group(1).lower()
    text = event.pattern_match.group(2)
    if text is None and event.reply_message:
        text = event.reply_message.text or event.reply_message.caption
    if kind not in table:
        return await event.edit(hbold("❌ Unknown Type. Types: " + ", ".join(table)), parse_mode="html")
    if not text:
        return await event.edit(hbold("❌ Write A Text After The Type Or Reply To A Text Message."), parse_mode="html")
    try:
        result = table[kind](text)
    except (ValueError, binascii.Error, UnicodeDecodeError):
        return await event.edit(hbold(f"❌ This Text Is Not Valid {kind} To {verb}."), parse_mode="html")
    note = " ( Shift 3 )" if kind == "caesar" else ""
    await event.edit(f"🔐 {verb.upper()} · {kind}{note}\n\n{result}"[:4000], parse_mode="")


@client.Command(command=r"Enc (\S+)(?: ([\s\S]+))?")
async def enc(event):
    await run(event, ENCODERS, "encode")


@client.Command(command=r"Dec (\S+)(?: ([\s\S]+))?")
async def dec(event):
    await run(event, DECODERS, "decode")


@client.Command(command=r"EncTypes")
async def enctypes(event):
    await event.edit(hbold("🔐 ENCODE TYPES\n\n" + "\n".join([
        "B64 · Base64", "B32 · Base32", "Hex · Hex Bytes", "Bin · Binary Bytes", "Url · URL Percent",
        "Html · HTML Entities", "Morse · Morse Code ( Letters And Digits )", "Rot13 · ROT13",
        "Rev · Reverse Text", "Caesar · Caesar Shift 3"])), parse_mode="html")
