import asyncio
import os
import re
import secrets

import fitz
from PIL import Image

from TNTSelf import client

__NAME__ = "PDF To Image"
__INFO__ = {
    "Help": "Convert PDF To Images / Text, Get PDF Info, And Build A PDF From Photos.",
    "Commands": {
        "{CMD}PDFToImage [Pages] [DPI]": {
            "Help": "Convert PDF Pages To Images. Pages: `all` (Default, Max 30), `3`, `2-5`, `1,4,7`. DPI: 72-300 (Default 150).",
            "Reply": ["PDF File"]},
        "{CMD}PDFToText [Page]": {"Help": "Extract Text Of A Page, Or `all` For A .txt File (Default 1).", "Reply": ["PDF File"]},
        "{CMD}PDFInfo": {"Help": "Pages, Size, Title/Author And Whether The PDF Is Encrypted.", "Reply": ["PDF File"]},
        "{CMD}ImageToPDF": {"Help": "Convert The Replied Photo (Or Image File) To A PDF. Use On Several Photos: ImageToPDF Add, Then ImageToPDF Done.",
                            "Reply": ["Photo"]},
        "{CMD}ImageToPDF <Add-Done-Clear>": {"Help": "Add: Queue The Replied Photo. Done: Build One PDF From All Queued Photos. Clear: Empty The Queue."},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "converting": "**{STR} Converting PDF File To Images ...**\n\n**{STR} Pages:** ( `{}` )",
    "converted": "**{STR} The PDF File Converted To Images!**",
    "extracting": "**{STR} Extracting PDF Page** ( `{}` ) **Text ...**",
    "extracted": "**{STR} The Text Of Page** ( `{}` ) **For PDF File:**\n\n`{}`",
    "notext": "**{STR} No Text Found On Page** ( `{}` )**.** The PDF May Be Scanned — Try `Ocr` On The Page Image.",
    "bad": "**{STR} Could Not Open The PDF:** `{}`",
    "info": "**֍ PDF Info**\n\n**֍ Pages:** `{}`\n**֍ Size:** `{}`\n**֍ Title:** `{}`\n**֍ Author:** `{}`\n**֍ Creator:** `{}`\n**֍ Encrypted:** `{}`\n**֍ Page Size:** `{}`",
    "pdfdone": "**{STR} The PDF Is Created!** ( `{}` Pages )",
    "queued": "**{STR} Photo Added To The PDF Queue.** Total: `{}`",
    "empty": "**{STR} The PDF Queue Is Empty.**",
    "cleared": "**{STR} The PDF Queue Is Cleared.**",
}
MAX_PAGES = 30


def parse_pages(spec, total):
    spec = (spec or "all").strip().lower()
    if spec in ("all", ""):
        return list(range(1, min(total, MAX_PAGES) + 1))
    pages = []
    for part in spec.split(","):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part.strip())
        if not m:
            raise ValueError("Invalid Pages")
        a = int(m.group(1))
        b = int(m.group(2) or a)
        pages += range(min(a, b), max(a, b) + 1)
    pages = [p for p in dict.fromkeys(pages) if 1 <= p <= total]
    if not pages:
        raise ValueError("No Such Pages")
    return pages[:MAX_PAGES]


async def _get_pdf(event):
    if reply := event.checkReply(["PDF File", "File"]):
        await event.edit(reply)
        return None
    if event.reply_message.file.size > client.MAX_SIZE:
        await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
        return None
    callback = event.progress(download=True)
    path = await event.reply_message.download_media(event.client.PATH, progress_callback=callback)
    try:
        doc = await asyncio.to_thread(fitz.open, path)
        if doc.needs_pass:
            raise ValueError("The PDF Is Password Protected")
    except Exception as exc:
        if path and os.path.exists(path):
            os.remove(path)
        await event.edit(client.getstrings(STRINGS)["bad"].format(str(exc)[:120]))
        return None
    return path, doc


def _render(doc, pages, dpi, folder, stem):
    paths = []
    zoom = dpi / 72
    for n in pages:
        pix = doc.load_page(n - 1).get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
        path = os.path.join(folder, f"PDF_{stem}_{n}.jpg")
        pix.save(path)
        paths.append(path)
    return paths


@client.Command(command=r"PDFToImage(?: ([\d,\-]+|all))?(?: (\d{2,3}))?")
async def pdftoimage(event):
    await event.edit(client.STRINGS["wait"])
    asyncio.create_task(pdftoimage_convert(event))


async def pdftoimage_convert(event):
    got = await _get_pdf(event)
    if not got:
        return
    path, doc = got
    images = []
    try:
        dpi = max(72, min(300, int(event.pattern_match.group(2) or 150)))
        try:
            pages = parse_pages(event.pattern_match.group(1), len(doc))
        except ValueError as exc:
            return await event.edit(f"**֍ ⚠️** `{exc}` — The PDF Has `{len(doc)}` Pages.")
        await event.edit(client.getstrings(STRINGS)["converting"].format(len(pages)))
        stem = re.sub(r"\W", "", os.path.splitext(os.path.basename(path))[0])[:8] or secrets.token_hex(2)
        for i in range(0, len(pages), 9):
            images = await asyncio.to_thread(_render, doc, pages[i:i + 9], dpi, event.client.PATH, stem)
            await event.respond(client.getstrings(STRINGS)["converted"], file=images)
            for ph in images:
                os.remove(ph)
            images = []
        await event.delete()
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["bad"].format(str(exc)[:120]))
    finally:
        doc.close()
        for p in [path] + images:
            if p and os.path.exists(p):
                os.remove(p)


@client.Command(command=r"PDFToText(?: (\d+|all))?")
async def pdftotext(event):
    await event.edit(client.STRINGS["wait"])
    asyncio.create_task(pdftotext_convert(event))


async def pdftotext_convert(event):
    got = await _get_pdf(event)
    if not got:
        return
    path, doc = got
    spec = (event.pattern_match.group(1) or "1").lower()
    try:
        if spec == "all":
            text = await asyncio.to_thread(lambda: "\n\n".join(f"--- Page {i + 1} ---\n{doc.load_page(i).get_text()}" for i in range(len(doc))))
            if not text.strip():
                return await event.edit(client.getstrings(STRINGS)["notext"].format("all"))
            out = event.client.PATH + f"PDFText-{secrets.token_hex(3)}.txt"
            with open(out, "w", encoding="utf-8") as fh:
                fh.write(text)
            try:
                await event.client.send_file(event.chat_id, out, caption=f"**֍ Text Of** `{len(doc)}` **Pages**")
            finally:
                os.remove(out)
            return await event.delete()
        page = min(max(int(spec), 1), len(doc))
        await event.edit(client.getstrings(STRINGS)["extracting"].format(page))
        text = (await asyncio.to_thread(lambda: doc.load_page(page - 1).get_text())).strip()
        if not text:
            return await event.edit(client.getstrings(STRINGS)["notext"].format(page))
        await event.edit(client.getstrings(STRINGS)["extracted"].format(page, text[:3500].replace("`", "'")))
    finally:
        doc.close()
        if os.path.exists(path):
            os.remove(path)


@client.Command(command="PDFInfo")
async def pdfinfo(event):
    await event.edit(client.STRINGS["wait"])
    got = await _get_pdf(event)
    if not got:
        return
    path, doc = got
    try:
        meta = doc.metadata or {}
        rect = doc.load_page(0).rect
        await event.edit(client.getstrings(STRINGS)["info"].format(
            len(doc), client.functions.convert_bytes(os.path.getsize(path)), meta.get("title") or "-", meta.get("author") or "-",
            meta.get("creator") or "-", "Yes" if doc.is_encrypted else "No", f"{round(rect.width)}x{round(rect.height)} pt"))
    finally:
        doc.close()
        os.remove(path)


def _queue(event):
    return event.client.DB.get_key("PDF_QUEUE") or []


def _build_pdf(images, out):
    pil = []
    for path in images:
        im = Image.open(path)
        if im.mode in ("RGBA", "LA", "P"):
            bg = Image.new("RGB", im.size, "white")
            im = im.convert("RGBA")
            bg.paste(im, mask=im.getchannel("A"))
            im = bg
        else:
            im = im.convert("RGB")
        pil.append(im)
    pil[0].save(out, "PDF", save_all=True, append_images=pil[1:], resolution=150.0)


@client.Command(command=r"ImageToPDF(?: (Add|Done|Clear))?")
async def imagetopdf(event):
    await event.edit(client.STRINGS["wait"])
    action = (event.pattern_match.group(1) or "").lower()
    queue = _queue(event)
    if action == "clear":
        for p in queue:
            if os.path.exists(p):
                os.remove(p)
        event.client.DB.del_key("PDF_QUEUE")
        return await event.edit(client.getstrings(STRINGS)["cleared"])
    files = []
    if action in ("", "add"):
        if reply := event.checkReply(["Photo", "File"]):
            return await event.edit(reply)
        saved = await event.reply_message.download_media(event.client.PATH + f"PDFQ-{secrets.token_hex(4)}")
        if action == "add":
            if len(queue) >= 40:
                os.remove(saved)
                return await event.edit("**֍ Queue Is Full (40).**")
            queue.append(saved)
            event.client.DB.set_key("PDF_QUEUE", queue)
            return await event.edit(client.getstrings(STRINGS)["queued"].format(len(queue)))
        files = [saved]
    else:  # done
        files = [p for p in queue if os.path.exists(p)]
        if not files:
            return await event.edit(client.getstrings(STRINGS)["empty"])
    out = event.client.PATH + f"Images-{secrets.token_hex(3)}.pdf"
    try:
        await asyncio.to_thread(_build_pdf, files, out)
        await event.client.send_file(event.chat_id, out, caption=client.getstrings(STRINGS)["pdfdone"].format(len(files)))
        await event.delete()
    except Exception as exc:
        await event.edit(client.getstrings(STRINGS)["bad"].format(str(exc)[:120]))
    finally:
        for p in files + [out]:
            if os.path.exists(p):
                os.remove(p)
        if action == "done":
            event.client.DB.del_key("PDF_QUEUE")
