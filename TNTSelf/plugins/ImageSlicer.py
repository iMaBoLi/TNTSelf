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
    "Help": "Photo Slicer: Numbered Grids, Instagram 3-column Profile Grids, Fixed-size Tiles, Optional Gap Trimming, Preview Sheet, ZIP And Album Delivery.",
    "Commands": {
        "{CMD}SSlice <Count>": {"Help": "Split A Replied Photo Into Count Tiles (1-100).", "Reply": ["Photo"], "Input": {"<Count>": "Total Number Of Tiles"}},
        "{CMD}SSliceGrid <Rows>x<Columns>": {"Help": "Split A Photo Into An Exact Rows × Columns Grid.", "Reply": ["Photo"]},
        "{CMD}SSliceInsta <Rows>": {"Help": "Instagram Profile Grid: 3 Square Columns, Numbered In Posting Order (Last Tile First).", "Reply": ["Photo"]},
        "{CMD}SSliceSize <Width>x<Height>": {"Help": "Cut Tiles Of A Fixed Pixel Size (Edge Tiles Keep The Remainder).", "Reply": ["Photo"]},
        "{CMD}SSliceAlbum <Rows>x<Columns>": {"Help": "Split And Send The Tiles As Albums (Up To 30 Tiles) In Addition To The ZIP.", "Reply": ["Photo"]},
    },
}
client.HELP.update({__NAME__: __INFO__})
MAX_TILES = 100
MAX_PIXELS = 80_000_000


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
    reply = getattr(event, "reply_message", None)
    is_image = reply and (getattr(reply, "photo", None) or (getattr(getattr(reply, "file", None), "mime_type", "") or "").startswith("image/"))
    if not is_image:
        return await event.edit("**֍ ⚠️ Reply To A Photo First.**")
    if a < 1 or b < 1:
        return await event.edit("**֍ ❌ Invalid Values.**")
    token = secrets.token_hex(6)
    workdir = Path(event.client.PATH) / f"slice-{token}"
    try:
        await event.edit("**֍ ✂️ Slicing Image...**")
        workdir.mkdir(parents=True, exist_ok=True)
        source = await reply.download_media(file=str(workdir / "source"))
        if not source:
            raise RuntimeError("Photo Download Failed")
        def work():
            with Image.open(source) as raw:
                image = ImageOps.exif_transpose(raw).convert("RGB")
                if image.width * image.height > MAX_PIXELS:
                    raise ValueError("Image Is Too Large To Process Safely.")
                row_edges, col_edges, box, reverse = _plan(image, mode, a, b)
                if box:
                    image = image.crop(box)
                count = (len(row_edges) - 1) * (len(col_edges) - 1)
                if count < 1 or count > MAX_TILES:
                    raise ValueError(f"The Result Would Have {count} Tiles; The Limit Is {MAX_TILES}.")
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
            raise ValueError("ZIP Exceeds The Configured Upload Size Limit.")
        note = ""
        if mode == "insta":
            note = ("\n📱 Post In Numeric Order, Tile 1 First (It Appears Bottom-right).")
        caption = ((f"🧩 Photo Split Into {len(tiles)} Tiles ({rows}×{columns}).\n📐 Processed Size: {size[0]}×{size[1]}\n📦 ZIP Contains Every Numbered Tile." + note))
        await event.client.send_file(event.chat_id, str(preview), caption=caption, reply_to=reply.id)
        if album:
            ordered = sorted(tiles, key=lambda t: t[1])[:30]
            for i in range(0, len(ordered), 10):
                await event.client.send_file(event.chat_id, [str(t[0]) for t in ordered[i:i + 10]], force_document=False)
        await event.client.send_file(event.chat_id, str(archive), caption="**֍ 🗂 Image Tiles · ZIP**")
        await event.delete()
    except Exception as exc:
        client.LOGS.exception("Image slicer failed")
        await event.edit(("**֍ ❌ Image Slicing Failed:** ") + str(exc)[:220])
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
        return await event.edit("**֍ ❌ The Grid Must Contain At Most 100 Tiles.**")
    await _slice(event, "grid", rows, columns)

@client.Command(command=r"SSliceAlbum\s+(\d+)\s*[xX×]\s*(\d+)")
async def slice_album(event):
    rows, columns = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    if rows * columns > 30:
        return await event.edit("**֍ ❌ Album Mode Supports Up To 30 Tiles.**")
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
        return await event.edit("**֍ ℹ️ Example: SSlice 9**")
    count = int(event.pattern_match.group(1))
    if count < 1 or count > MAX_TILES:
        return await event.edit("**֍ ❌ Count Must Be Between 1 And 100.**")
    rows, columns = _grid_for_count(count)
    await _slice(event, "grid", rows, columns)
