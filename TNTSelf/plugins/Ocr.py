"""Offline OCR on top of the local Tesseract engine (no websites, no API keys)."""
import asyncio
import csv
import io
import os
import re
import secrets
import shutil
import subprocess
from html import escape

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from TNTSelf import client

__NAME__ = "Ocr"
__INFO__ = {
    "Help": "Offline OCR (Tesseract): Read Text From Photos, Image Files And PDFs In 100+ Languages, With "
            "Automatic Cleanup, Deskew, Confidence Score, Word Boxes And Searchable PDF Output.",
    "Commands": {
        "{CMD}Ocr [Lang] [Options]": {
            "Help": "Extract Text From The Replied Photo, Image File Or PDF.",
            "Reply": ["Photo", "File"],
            "Input": {
                "[Lang]": "Language Code(s) Joined With +, e.g. Fa, En, Fa+En, Ar (Default: Saved Language, Else Fa+En)",
                "[Options]": "Txt (Send As File) | Box (Annotated Image) | Pdf (Searchable PDF) | Hard (Strong Cleanup For "
                             "Bad Photos) | Raw (No Cleanup) | Psm=<0-13> | Pages=<1-10> (PDF Pages) | Conf (Word Confidence)",
            },
        },
        "{CMD}OcrLang <Lang>": {"Help": "Set Your Default OCR Language(s), e.g. OcrLang Fa+En."},
        "{CMD}OcrLangs": {"Help": "List The OCR Languages Installed On This Server."},
        "{CMD}OcrInfo": {"Help": "Show The OCR Engine Version And Installed Languages Count."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "noengine": "**{STR} The OCR Engine (Tesseract) Is Not Installed On This Server!**\nRedeploy With The Latest Dockerfile.",
    "notlang": "**{STR} The Entered Language Is Not Installed!** ( `{}` )\nUse `OcrLangs`.",
    "notcom": "**{STR} The Extract Text Not Completed!**\n**֍ Error:** ( `{}` )",
    "notresult": "**{STR} No Text Was Found In This Image!**\nTry `Ocr hard` For Low Quality Photos.",
    "result": "**{STR} Text Extracted!**\n**֍ Language:** `{}` · **Confidence:** `{}` · **Words:** `{}`\n\n{}",
    "langs": "**{STR} Installed OCR Languages** (`{}`):\n\n{}",
    "setlang": "**{STR} The Default OCR Language:** ( `{}` )",
    "info": "**{STR} OCR Engine**\n\n**֍ Version:** `{}`\n**֍ Languages:** `{}`\n**֍ Default:** `{}`",
}

ALIASES = {
    "fa": "fas", "persian": "fas", "farsi": "fas", "en": "eng", "english": "eng", "ar": "ara", "arabic": "ara",
    "de": "deu", "ger": "deu", "german": "deu", "fr": "fra", "fre": "fra", "french": "fra", "es": "spa", "spanish": "spa",
    "ru": "rus", "russian": "rus", "tr": "tur", "turkish": "tur", "it": "ita", "italian": "ita", "ja": "jpn",
    "jp": "jpn", "japanese": "jpn", "ko": "kor", "korean": "kor", "zh": "chi_sim", "chs": "chi_sim", "cn": "chi_sim",
    "zht": "chi_tra", "hi": "hin", "hindi": "hin", "pt": "por", "nl": "nld", "dut": "nld", "pl": "pol", "uk": "ukr",
    "he": "heb", "ur": "urd", "ps": "pus", "ku": "kur", "az": "aze", "sv": "swe", "el": "ell", "th": "tha",
    "vi": "vie", "id": "ind",
}
DEFAULT_LANG = "fas+eng"
FLAGS = {"txt", "box", "pdf", "hard", "raw", "conf"}
MAX_TEXT = 3300


# ------------------------------------------------------------------ engine

def engine():
    return shutil.which("tesseract")


def _run(args, timeout=120):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")


def installed_langs():
    if not engine():
        return []
    result = _run([engine(), "--list-langs"], 20)
    langs = [x.strip() for x in (result.stdout or result.stderr).splitlines()[1:] if x.strip()]
    return sorted(x for x in langs if x != "osd")


def engine_version():
    if not engine():
        return "-"
    out = _run([engine(), "--version"], 20)
    return ((out.stdout or out.stderr).splitlines() or ["-"])[0]


def resolve_langs(text, available):
    """Turn 'fa+en' into 'fas+eng'. Returns (lang_string, missing_name)."""
    codes = []
    for part in re.split(r"[+,]", (text or "").strip().lower()):
        part = part.strip()
        if not part:
            continue
        code = ALIASES.get(part, part)
        if code not in available:
            lowered = {a.lower(): a for a in available}
            code = lowered.get(code.lower())
        if not code:
            return None, part
        codes.append(code)
    return "+".join(dict.fromkeys(codes)), None


# ------------------------------------------------------------------ image cleanup

def _deskew(gray):
    """Straighten slightly rotated text using OpenCV when available."""
    try:
        import cv2
        import numpy as np
        arr = np.array(gray)
        thresh = cv2.threshold(cv2.bitwise_not(arr), 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
        coords = np.column_stack(np.where(thresh > 0))
        if len(coords) < 200:
            return gray
        angle = cv2.minAreaRect(coords)[-1]
        angle = -(90 + angle) if angle < -45 else -angle
        if 0.4 < abs(angle) < 15:
            return gray.rotate(-angle, resample=Image.BICUBIC, expand=True, fillcolor=255)
    except Exception:
        pass
    return gray


def preprocess(path, mode):
    """Return the path of a cleaned PNG. ``mode``: raw | auto | hard."""
    with Image.open(path) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):
            flat = Image.new("RGB", img.size, (255, 255, 255))
            flat.paste(img.convert("RGBA"), mask=img.convert("RGBA").split()[3])
            img = flat
        img = img.convert("RGB")
        if mode != "raw":
            longest = max(img.size)
            if longest < 1800:
                scale = min(3.0, 1800 / longest)
                img = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
            elif longest > 5000:
                img.thumbnail((5000, 5000), Image.LANCZOS)
            gray = ImageOps.autocontrast(img.convert("L"), cutoff=1)
            gray = _deskew(gray)
            if mode == "hard":
                try:
                    import cv2
                    import numpy as np
                    arr = cv2.fastNlMeansDenoising(np.array(gray), None, 12, 7, 21)
                    arr = cv2.adaptiveThreshold(arr, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 41, 15)
                    gray = Image.fromarray(arr)
                except Exception:
                    gray = gray.filter(ImageFilter.MedianFilter(3)).point(lambda v: 255 if v > 150 else 0)
            else:
                gray = gray.filter(ImageFilter.SHARPEN)
            img = gray
        out = f"{path}.ocr.png"
        img.save(out, dpi=(300, 300))
        return out


# ------------------------------------------------------------------ recognition

def recognize(image, langs, psm):
    """Return (text, words) where words = [(text, conf, x, y, w, h)]."""
    base = [engine(), image, "stdout", "-l", langs, "--psm", str(psm), "--oem", "1"]
    text = _run(base, 150)
    if text.returncode != 0 and not text.stdout:
        raise RuntimeError((text.stderr or "Tesseract Failed").strip().splitlines()[-1][:150])
    words = []
    tsv = _run(base + ["tsv"], 150).stdout
    for row in csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE):
        try:
            conf = float(row.get("conf", -1))
            word = (row.get("text") or "").strip()
            if conf >= 0 and word:
                words.append((word, conf, int(row["left"]), int(row["top"]), int(row["width"]), int(row["height"])))
        except (TypeError, ValueError, KeyError):
            continue
    return text.stdout.strip(), words


def make_pdf(image, langs, psm, out_base):
    result = _run([engine(), image, out_base, "-l", langs, "--psm", str(psm), "--oem", "1", "pdf"], 200)
    path = out_base + ".pdf"
    if not os.path.exists(path):
        raise RuntimeError((result.stderr or "PDF Creation Failed").strip().splitlines()[-1][:150])
    return path


def draw_boxes(image, words, output):
    with Image.open(image) as img:
        canvas = img.convert("RGB")
    draw = ImageDraw.Draw(canvas)
    for word, conf, x, y, w, h in words:
        color = (40, 190, 80) if conf >= 80 else (240, 170, 30) if conf >= 55 else (220, 60, 60)
        draw.rectangle((x, y, x + w, y + h), outline=color, width=max(2, canvas.width // 600))
    canvas.thumbnail((2400, 2400), Image.LANCZOS)
    canvas.save(output, "JPEG", quality=90)


def pdf_pages(path, count, token, folder):
    import fitz
    doc = fitz.open(path)
    pages = []
    try:
        for index in range(min(count, doc.page_count)):
            png = os.path.join(folder, f"OcrPage-{token}-{index}.png")
            doc.load_page(index).get_pixmap(matrix=fitz.Matrix(3, 3)).save(png)
            pages.append(png)
    finally:
        doc.close()
    return pages


def parse_args(text, available, saved):
    opts = {"lang": None, "flags": set(), "psm": 3, "pages": 3}
    langtext = None
    for token in (text or "").split():
        low = token.lower()
        if low in FLAGS:
            opts["flags"].add(low)
        elif re.fullmatch(r"psm=\d+", low):
            opts["psm"] = max(0, min(int(low[4:]), 13))
        elif re.fullmatch(r"pages=\d+", low):
            opts["pages"] = max(1, min(int(low[6:]), 10))
        else:
            langtext = low
    if langtext:
        opts["lang"], missing = resolve_langs(langtext, available)
        opts["missing"] = missing
    else:
        opts["lang"], _ = resolve_langs(saved or DEFAULT_LANG, available)
        if not opts["lang"]:
            opts["lang"] = "eng" if "eng" in available else (available[0] if available else "eng")
        opts["missing"] = None
    return opts


def quality(words):
    if not words:
        return "-"
    return f"{sum(w[1] for w in words) / len(words):.0f}%"


# ------------------------------------------------------------------ commands

@client.Command(command="Ocr(?: ([\\s\\S]*))?", limitCmd=60)
async def ocrcommand(event):
    strings = client.getstrings(STRINGS)
    await event.edit(client.STRINGS["wait"])
    if not engine():
        return await event.edit(strings["noengine"])
    if reply := event.checkReply(["Photo", "File"]):
        return await event.edit(reply)
    available = await asyncio.to_thread(installed_langs)
    opts = parse_args(event.pattern_match.group(1), available, event.client.DB.get_key("OCR_LANG"))
    if opts["missing"]:
        return await event.edit(strings["notlang"].format(opts["missing"]))
    flags, langs = opts["flags"], opts["lang"]
    mode = "raw" if "raw" in flags else "hard" if "hard" in flags else "auto"
    token = secrets.token_hex(nbytes=4)
    folder = event.client.PATH
    temp = []
    try:
        source = await event.reply_message.download_media(folder + f"Ocr-{token}")
        if not source:
            return await event.edit(strings["notcom"].format("Download Failed"))
        temp.append(source)
        if source.lower().endswith(".pdf"):
            images = await asyncio.to_thread(pdf_pages, source, opts["pages"], token, folder)
            temp += images
        else:
            images = [source]
        cleaned = []
        for image in images:
            path = await asyncio.to_thread(preprocess, image, mode)
            cleaned.append(path)
            temp.append(path)
        texts, all_words, boxes = [], [], []
        for number, path in enumerate(cleaned, 1):
            text, words = await asyncio.to_thread(recognize, path, langs, opts["psm"])
            texts.append(text if len(cleaned) == 1 else f"--- Page {number} ---\n{text}")
            all_words += words
            boxes.append((path, words))
        result = "\n\n".join(t for t in texts if t.strip()).strip()
        if not result:
            return await event.edit(strings["notresult"])
        chat = event.chat_id
        if "box" in flags:
            for number, (path, words) in enumerate(boxes[:3], 1):
                out = folder + f"OcrBox-{token}-{number}.jpg"
                temp.append(out)
                await asyncio.to_thread(draw_boxes, path, words, out)
                await event.client.send_file(chat, out, caption=f"**֍ OCR Boxes** · `{quality(words)}`")
        if "pdf" in flags:
            base = folder + f"OcrPdf-{token}"
            pdf = await asyncio.to_thread(make_pdf, cleaned[0], langs, opts["psm"], base)
            temp.append(pdf)
            await event.client.send_file(chat, pdf, force_document=True, caption="**֍ Searchable PDF** (First Page)")
        if "conf" in flags and all_words:
            weak = sorted(all_words, key=lambda w: w[1])[:10]
            result += "\n\n" + "Low Confidence: " + ", ".join(f"{w[0]} ({w[1]:.0f}%)" for w in weak)
        if "txt" in flags or len(result) > MAX_TEXT:
            out = folder + f"OCR-{token}.txt"
            temp.append(out)
            with open(out, "w", encoding="utf-8") as handle:
                handle.write(result)
            await event.client.send_file(chat, out, force_document=True,
                                         caption=f"**֍ OCR** · `{langs}` · `{quality(all_words)}` · `{len(all_words)}` Words")
            return await event.delete()
        await event.edit(strings["result"].format(langs, quality(all_words), len(all_words),
                                                  "`" + result.replace("`", "'") + "`"))
    except subprocess.TimeoutExpired:
        await event.edit(strings["notcom"].format("OCR Timed Out"))
    except Exception as exc:
        client.LOGS.warning("OCR failed: %s", type(exc).__name__)
        await event.edit(strings["notcom"].format(str(exc).replace("`", "'")[:150]))
    finally:
        for path in temp:
            try:
                if path and os.path.exists(path):
                    os.remove(path)
            except OSError:
                pass


@client.Command(command="OcrLang (.*)")
async def ocrlang(event):
    strings = client.getstrings(STRINGS)
    if not engine():
        return await event.edit(strings["noengine"])
    available = await asyncio.to_thread(installed_langs)
    langs, missing = resolve_langs(event.pattern_match.group(1), available)
    if not langs:
        return await event.edit(strings["notlang"].format(missing or event.pattern_match.group(1)))
    event.client.DB.set_key("OCR_LANG", langs)
    await event.edit(strings["setlang"].format(langs))


@client.Command(command="OcrLangs")
async def ocrlangs(event):
    strings = client.getstrings(STRINGS)
    if not engine():
        return await event.edit(strings["noengine"])
    available = await asyncio.to_thread(installed_langs)
    rows = " ".join(f"`{x}`" for x in available)
    short = ", ".join(f"`{k}`={v}" for k, v in list(ALIASES.items())[:14])
    await event.edit(strings["langs"].format(len(available), rows) + f"\n\n**֍ Shortcuts:** {short}")


@client.Command(command="OcrInfo")
async def ocrinfo(event):
    strings = client.getstrings(STRINGS)
    if not engine():
        return await event.edit(strings["noengine"])
    available = await asyncio.to_thread(installed_langs)
    version = await asyncio.to_thread(engine_version)
    await event.edit(strings["info"].format(version, len(available), event.client.DB.get_key("OCR_LANG") or DEFAULT_LANG))
