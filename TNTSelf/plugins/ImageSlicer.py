from __future__ import annotations

import math
import os
import secrets
import zipfile
from pathlib import Path

from PIL import Image, ImageOps, ImageDraw

from TNTSelf import client

__NAME__ = "Image Slicer"
__INFO__ = {
    "Help": "Split a photo into a numbered grid, preview it and download all tiles as ZIP.",
    "Help_fa": "تقسیم عکس به کاشی‌های شماره‌دار همراه پیش‌نمایش و فایل ZIP.",
    "Commands": {
        "{CMD}SSlice <Count>": {"Help": "Split a replied photo into Count tiles (1-100).", "Help_fa": "تقسیم عکس ریپلای‌شده به تعداد کاشی دلخواه (۱ تا ۱۰۰).", "Reply": ["Photo"], "Input": {"<Count>": {"en": "Total number of tiles", "fa": "تعداد کل کاشی‌ها"}}},
        "{CMD}SSliceGrid <Rows>x<Columns>": {"Help": "Split a photo into an exact rows × columns grid.", "Help_fa": "تقسیم عکس به تعداد سطر و ستون مشخص.", "Reply": ["Photo"]},
    },
}
client.HELP.update({__NAME__: __INFO__})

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

def _make_tiles(image, rows, columns, directory, token):
    width, height = image.size
    tiles = []
    for row in range(rows):
        y0 = round(row * height / rows)
        y1 = round((row + 1) * height / rows)
        for column in range(columns):
            x0 = round(column * width / columns)
            x1 = round((column + 1) * width / columns)
            tile = image.crop((x0, y0, x1, y1))
            number = row * columns + column + 1
            path = directory / f"tile-{number:03d}.png"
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

async def _slice(event, rows, columns):
    reply = getattr(event, "reply_message", None)
    if not reply or not getattr(reply, "photo", None):
        return await event.edit("⚠️ به یک عکس ریپلای کن." if _fa(event) else "⚠️ Reply to a photo first.")
    if rows < 1 or columns < 1 or rows * columns > 100:
        return await event.edit("❌ تعداد سطر و ستون باید بین ۱ تا ۱۰۰ کاشی باشد." if _fa(event) else "❌ The grid must contain 1-100 tiles.")
    token = secrets.token_hex(6)
    workdir = Path(event.client.PATH) / f"slice-{token}"
    source = archive = preview = None
    await event.edit("✂️ در حال تقسیم عکس..." if _fa(event) else "✂️ Slicing image...")
    try:
        workdir.mkdir(parents=True, exist_ok=True)
        source = await reply.download_media(file=str(workdir / "source"))
        if not source:
            raise RuntimeError("Photo download failed")
        with Image.open(source) as raw:
            image = ImageOps.exif_transpose(raw).convert("RGB")
            if image.width * image.height > 80_000_000:
                raise ValueError("Image is too large to process safely.")
            tiles = _make_tiles(image, rows, columns, workdir, token)
        archive = workdir / f"image-tiles-{rows}x{columns}.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for tile_path, number, row, col in tiles:
                zf.write(tile_path, arcname=f"tile-{number:03d}-r{row}-c{col}.png")
        preview = workdir / "preview.jpg"
        _preview(tiles, min(columns, 5), preview)
        if archive.stat().st_size > client.MAX_SIZE:
            raise ValueError("ZIP exceeds the configured upload size limit.")
        caption = (f"🧩 عکس به {len(tiles)} کاشی ({rows}×{columns}) تقسیم شد.\n📦 فایل ZIP شامل تمام کاشی‌هاست."
                   if _fa(event) else f"🧩 Photo split into {len(tiles)} tiles ({rows}×{columns}).\n📦 ZIP contains every numbered tile.")
        await event.client.send_file(event.chat_id, str(preview), caption=caption)
        await event.client.send_file(event.chat_id, str(archive), caption="🗂 Image tiles · ZIP")
        await event.delete()
    except Exception as exc:
        client.LOGS.exception("Image slicer failed")
        await event.edit(("❌ تقسیم عکس ناموفق بود: " if _fa(event) else "❌ Image slicing failed: ") + str(exc)[:220])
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

@client.Command(command=r"SSliceGrid\s+(\d+)\s*[xX×]\s*(\d+)")
async def slice_grid(event):
    await _slice(event, int(event.pattern_match.group(1)), int(event.pattern_match.group(2)))

@client.Command(command=r"SSlice\s+(\d+)")
async def slice_count(event):
    count = int(event.pattern_match.group(1))
    if count < 1 or count > 100:
        return await event.edit("❌ تعداد باید بین ۱ تا ۱۰۰ باشد." if _fa(event) else "❌ Count must be between 1 and 100.")
    rows, columns = _grid_for_count(count)
    await _slice(event, rows, columns)
