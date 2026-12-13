from __future__ import annotations

import asyncio
import math
import os
import secrets
import zipfile
from pathlib import Path

from PIL import Image, ImageOps, ImageDraw

from TNTSelf import client

__NAME__ = "Image Slicer"
__INFO__ = {
    "Help": "Photo slicer: numbered grids, Instagram 3-column profile grids, fixed-size tiles, optional gap trimming, preview sheet, ZIP and album delivery.",
    "Help_fa": "برش عکس: شبکه شماره‌دار، شبکه ۳ ستونه اینستاگرام، برش با اندازه ثابت، پیش‌نمایش، فایل ZIP و ارسال آلبومی.",
    "Commands": {
        "{CMD}SSlice <Count>": {"Help": "Split a replied photo into Count tiles (1-100).", "Help_fa": "تقسیم عکس ریپلای‌شده به تعداد کاشی دلخواه (۱ تا ۱۰۰).", "Reply": ["Photo"], "Input": {"<Count>": {"en": "Total number of tiles", "fa": "تعداد کل کاشی‌ها"}}},
        "{CMD}SSliceGrid <Rows>x<Columns>": {"Help": "Split a photo into an exact rows × columns grid.", "Help_fa": "تقسیم عکس به تعداد سطر و ستون مشخص.", "Reply": ["Photo"]},
        "{CMD}SSliceInsta <Rows>": {"Help": "Instagram profile grid: 3 square columns, numbered in posting order (last tile first).", "Help_fa": "شبکه پروفایل اینستاگرام: ۳ ستون مربعی با شماره‌گذاری به ترتیب پست کردن.", "Reply": ["Photo"]},
        "{CMD}SSliceSize <Width>x<Height>": {"Help": "Cut tiles of a fixed pixel size (edge tiles keep the remainder).", "Help_fa": "برش به کاشی‌هایی با اندازه ثابت پیکسلی.", "Reply": ["Photo"]},
        "{CMD}SSliceAlbum <Rows>x<Columns>": {"Help": "Split and send the tiles as albums (up to 30 tiles) in addition to the ZIP.", "Help_fa": "برش و ارسال کاشی‌ها به صورت آلبوم (تا ۳۰ کاشی) علاوه بر ZIP.", "Reply": ["Photo"]},
    },
}
client.HELP.update({__NAME__: __INFO__})
MAX_TILES = 100
MAX_PIXELS = 80_000_000

def _fa(event):
    try:
        from TNTSelf.functions.i18n import get_language
        account = getattr(event.client, "user", None) or event.client
        db = getattr(account, "DB", None) or getattr(event.client, "DB", None)
        return get_language("self", account_db=db, global_db=client.DB) == "fa"
    except Exception:
        return False

def _grid_for_count(count):
    # Use exact factor pairs so the requested tile count is never exceeded.
    for rows in range(max(1, math.isqrt(count)), 0, -1):
        if count % rows == 0:
            return rows, count // rows
    return 1, count

def _edges(total, parts):
    return [round(i * total / parts) for i in range(parts + 1)]

def _fixed_edges(total, step):
    edges = list(range(0, total, step)) + [total]
    return edges if len(edges) > 1 else [0, total]

def _make_tiles(image, row_edges, col_edges, directory, reverse=False):
    rows, columns = len(row_edges) - 1, len(col_edges) - 1
    fmt = "JPEG" if image.width * image.height > 12_000_000 else "PNG"
    ext = "jpg" if fmt == "JPEG" else "png"
    tiles = []
    for row in range(rows):
        for column in range(columns):
            tile = image.crop((col_edges[column], row_edges[row], col_edges[column + 1], row_edges[row + 1]))
            index = row * columns + column
            number = rows * columns - index if reverse else index + 1
            path = directory / f"tile-{number:03d}.{ext}"
            if fmt == "JPEG":
                tile.save(path, "JPEG", quality=95, subsampling=0)
            else:
                tile.save(path, "PNG", optimize=True)
            tiles.append((path, number, row + 1, column + 1))
    return tiles

def _preview(tiles, columns, path):
    thumb_w, thumb_h, gap, label_h = 240, 180, 12, 28
    rows = math.ceil(len(tiles) / columns)
    canvas = Image.new("RGB", (columns * thumb_w + (columns + 1) * gap,
                               rows * (thumb_h + label_h) + (rows + 1) * gap), "#20242c")
    draw = ImageDraw.Draw(canvas)
    for index, (tile_path, number, row, col) in enumerate(tiles):
        with Image.open(tile_path) as source:
            thumb = ImageOps.contain(source.convert("RGB"), (thumb_w, thumb_h))
        x = gap + (index % columns) * (thumb_w + gap)
        y = gap + (index // columns) * (thumb_h + label_h + gap)
        canvas.paste(thumb, (x + (thumb_w - thumb.width) // 2, y + (thumb_h - thumb.height) // 2))
        draw.text((x + 6, y + thumb_h + 5), f"Tile {number:03d}  ·  R{row} C{col}", fill="white")
    canvas.save(path, "JPEG", quality=88, optimize=True)

def _plan(image, mode, a, b):
    """Return (row_edges, col_edges, crop_box_or_None, reverse)."""
    w, h = image.size
    if mode == "grid":
        return _edges(h, a), _edges(w, b), None, False
    if mode == "insta":
        rows = a
        side = max(1, min(w // 3, h // rows))
        width = side * 3
        left, top = (w - width) // 2, (h - side * rows) // 2
        box = (left, top, left + width, top + side * rows)
        return _edges(side * rows, rows), _edges(width, 3), box, True
    return _fixed_edges(h, b), _fixed_edges(w, a), None, False

async def _slice(event, mode, a, b, album=False):
    fa = _fa(event)
    reply = getattr(event, "reply_message", None)
    is_image = reply and (getattr(reply, "photo", None) or (getattr(getattr(reply, "file", None), "mime_type", "") or "").startswith("image/"))
    if not is_image:
        return await event.edit("⚠️ به یک عکس ریپلای کن." if fa else "⚠️ Reply to a photo first.")
    if a < 1 or b < 1:
        return await event.edit("❌ مقادیر نامعتبر است." if fa else "❌ Invalid values.")
    token = secrets.token_hex(6)
    workdir = Path(event.client.PATH) / f"slice-{token}"
    try:
        await event.edit("✂️ در حال تقسیم عکس..." if fa else "✂️ Slicing image...")
        workdir.mkdir(parents=True, exist_ok=True)
        source = await reply.download_media(file=str(workdir / "source"))
        if not source:
            raise RuntimeError("Photo download failed")
        def work():
            with Image.open(source) as raw:
                image = ImageOps.exif_transpose(raw).convert("RGB")
                if image.width * image.height > MAX_PIXELS:
                    raise ValueError("Image is too large to process safely.")
                row_edges, col_edges, box, reverse = _plan(image, mode, a, b)
                if box:
                    image = image.crop(box)
                count = (len(row_edges) - 1) * (len(col_edges) - 1)
                if count < 1 or count > MAX_TILES:
                    raise ValueError(f"The result would have {count} tiles; the limit is {MAX_TILES}.")
                tiles = _make_tiles(image, row_edges, col_edges, workdir, reverse)
                archive = workdir / f"image-tiles-{len(row_edges) - 1}x{len(col_edges) - 1}.zip"
                with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
                    for tile_path, number, row, col in tiles:
                        zf.write(tile_path, arcname=f"tile-{number:03d}-r{row}-c{col}{tile_path.suffix}")
                preview = workdir / "preview.jpg"
                _preview(tiles, min(len(col_edges) - 1, 5), preview)
                return tiles, archive, preview, len(row_edges) - 1, len(col_edges) - 1, image.size
        tiles, archive, preview, rows, columns, size = await asyncio.to_thread(work)
        if archive.stat().st_size > client.MAX_SIZE:
            raise ValueError("ZIP exceeds the configured upload size limit.")
        note = ""
        if mode == "insta":
            note = ("\n📱 ترتیب پست: از کاشی ۱ شروع کن (آخرین کاشی را اول پست کن)." if fa else "\n📱 Post in numeric order, tile 1 first (it appears bottom-right).")
        caption = (f"🧩 عکس به {len(tiles)} کاشی ({rows}×{columns}) تقسیم شد.\n📐 اندازه برش‌خورده: {size[0]}×{size[1]}\n📦 ZIP شامل تمام کاشی‌هاست." + note
                   if fa else f"🧩 Photo split into {len(tiles)} tiles ({rows}×{columns}).\n📐 Processed size: {size[0]}×{size[1]}\n📦 ZIP contains every numbered tile." + note)
        await event.client.send_file(event.chat_id, str(preview), caption=caption, reply_to=reply.id)
        if album:
            ordered = sorted(tiles, key=lambda t: t[1])[:30]
            for i in range(0, len(ordered), 10):
                await event.client.send_file(event.chat_id, [str(t[0]) for t in ordered[i:i + 10]], force_document=False)
        await event.client.send_file(event.chat_id, str(archive), caption="🗂 Image tiles · ZIP")
        await event.delete()
    except Exception as exc:
        client.LOGS.exception("Image slicer failed")
        await event.edit(("❌ تقسیم عکس ناموفق بود: " if fa else "❌ Image slicing failed: ") + str(exc)[:220])
    finally:
        try:
            if workdir.exists():
                for item in workdir.iterdir():
                    try:
                        item.unlink()
                    except OSError:
                        pass
                workdir.rmdir()
        except OSError:
            client.LOGS.warning("Could not clean ImageSlicer temporary files")

def _bad_grid(event, rows, columns):
    return rows * columns > MAX_TILES

@client.Command(command=r"SSliceGrid\s+(\d+)\s*[xX×]\s*(\d+)")
async def slice_grid(event):
    rows, columns = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    if _bad_grid(event, rows, columns):
        return await event.edit("❌ تعداد کاشی‌ها نباید از ۱۰۰ بیشتر شود." if _fa(event) else "❌ The grid must contain at most 100 tiles.")
    await _slice(event, "grid", rows, columns)

@client.Command(command=r"SSliceAlbum\s+(\d+)\s*[xX×]\s*(\d+)")
async def slice_album(event):
    rows, columns = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    if rows * columns > 30:
        return await event.edit("❌ حالت آلبوم حداکثر ۳۰ کاشی دارد." if _fa(event) else "❌ Album mode supports up to 30 tiles.")
    await _slice(event, "grid", rows, columns, album=True)

@client.Command(command=r"SSliceInsta\s+(\d{1,2})")
async def slice_insta(event):
    await _slice(event, "insta", int(event.pattern_match.group(1)), 3)

@client.Command(command=r"SSliceSize\s+(\d{2,5})\s*[xX×]\s*(\d{2,5})")
async def slice_size(event):
    await _slice(event, "size", int(event.pattern_match.group(1)), int(event.pattern_match.group(2)))

@client.Command(command=r"SSlice (\d*)")
async def slice_count(event):
    if not event.pattern_match.group(1):
        return await event.edit("ℹ️ مثال: SSlice 9" if _fa(event) else "ℹ️ Example: SSlice 9")
    count = int(event.pattern_match.group(1))
    if count < 1 or count > MAX_TILES:
        return await event.edit("❌ تعداد باید بین ۱ تا ۱۰۰ باشد." if _fa(event) else "❌ Count must be between 1 and 100.")
    rows, columns = _grid_for_count(count)
    await _slice(event, "grid", rows, columns)
