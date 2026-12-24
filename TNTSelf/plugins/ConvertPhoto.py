from TNTSelf import client
from PIL import Image, ImageOps
import asyncio
import os
import secrets

__NAME__ = "Convert Photo"
__INFO__ = {
    "Help": "To Convert Your Photo Formats!",
    "Commands": {
        "{CMD}ToPhoto": {"Help": "Sticker To Photo (Transparent Areas Become White)", "Reply": ["Sticker"]},
        "{CMD}ToSticker": {"Help": "Photo To Sticker (Resized To 512px, Keeps Transparency)", "Reply": ["Photo"]},
        "{CMD}ToJPG": {"Help": "PNG Photo To JPG (Transparent Areas Become White)", "Reply": ["PNG Photo"]},
        "{CMD}ToPNG": {"Help": "JPG Photo To PNG", "Reply": ["JPG Photo"]},
        "{CMD}ToWebP": {"Help": "Photo To WebP File", "Reply": ["Photo"]},
        "{CMD}ToPDF": {"Help": "Photo To PDF File", "Reply": ["Photo"]},
        "{CMD}ToICO": {"Help": "Photo To ICO Icon File (Up To 256px)", "Reply": ["Photo"]},
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "tophoto": "**{STR} The Sticker Converted To Photo!**",
    "tojpg": "**{STR} The PNG Photo Converted To JPG Photo!**",
    "topng": "**{STR} The JPG Photo Converted To PNG Photo!**",
    "tosticker": "**{STR} The Photo Converted To Sticker!**",
    "towebp": "**{STR} The Photo Converted To WebP!**",
    "topdf": "**{STR} The Photo Converted To PDF!**",
    "toico": "**{STR} The Photo Converted To ICO!**",
    "error": "**{STR} Convert Failed:** `{}`",
}


def flatten(img, background=(255, 255, 255)):
    """RGB copy where transparency is painted over a background instead of turning black."""
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        base = Image.new("RGB", rgba.size, background)
        base.paste(rgba, mask=rgba.split()[3])
        return base
    return img.convert("RGB")


def convert(path, output, kind):
    with Image.open(path) as source:
        if kind == "jpg":
            flatten(source).save(output, "JPEG", quality=95)
        elif kind == "png":
            ImageOps.exif_transpose(source).convert("RGBA").save(output, "PNG")
        elif kind == "sticker":
            img = ImageOps.exif_transpose(source).convert("RGBA")
            img.thumbnail((512, 512), Image.LANCZOS)
            img.save(output, "WEBP", lossless=True)
        elif kind == "webp":
            ImageOps.exif_transpose(source).convert("RGBA").save(output, "WEBP", quality=92)
        elif kind == "pdf":
            flatten(source).save(output, "PDF", resolution=150.0)
        elif kind == "ico":
            img = ImageOps.exif_transpose(source).convert("RGBA")
            side = min(256, max(img.size))
            img = ImageOps.pad(img, (side, side), color=(0, 0, 0, 0))
            img.save(output, "ICO", sizes=[(s, s) for s in (16, 32, 48, 64, 128, 256) if s <= side])


async def process(event, expected, kind, ext, key, **send):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(expected):
        return await event.edit(reply)
    photo = newfile = None
    try:
        photo = await event.reply_message.download_media(event.client.PATH)
        newfile = event.client.PATH + f"Convert-{secrets.token_hex(3)}.{ext}"
        await asyncio.to_thread(convert, photo, newfile, kind)
        if kind == "sticker":
            await event.client.send_sticker(event.chat_id, newfile)
        else:
            await event.client.send_file(event.chat_id, newfile, caption=client.getstrings(STRINGS)[key], **send)
        await event.delete()
    except Exception as exc:
        client.LOGS.exception("Convert photo failed")
        await event.edit(client.getstrings(STRINGS)["error"].format(str(exc)[:80]))
    finally:
        for path in (photo, newfile):
            if path and os.path.exists(path):
                os.remove(path)


@client.Command(command="ToPhoto")
async def tophoto(event):
    await process(event, ["Sticker"], "jpg", "jpg", "tophoto")


@client.Command(command="ToSticker")
async def tosticker(event):
    await process(event, ["Photo"], "sticker", "webp", "tosticker")


@client.Command(command="ToJPG")
async def tojpg(event):
    await process(event, ["PNG Photo"], "jpg", "jpg", "tojpg")


@client.Command(command="ToPNG")
async def topng(event):
    await process(event, ["JPG Photo"], "png", "png", "topng", force_document=True)


@client.Command(command="ToWebP")
async def towebp(event):
    await process(event, ["Photo"], "webp", "webp", "towebp", force_document=True)


@client.Command(command="ToPDF")
async def topdf(event):
    await process(event, ["Photo"], "pdf", "pdf", "topdf", force_document=True)


@client.Command(command="ToICO")
async def toico(event):
    await process(event, ["Photo"], "ico", "ico", "toico", force_document=True)
