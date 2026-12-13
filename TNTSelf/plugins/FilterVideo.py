from __future__ import annotations

import asyncio
import os
import secrets
from pathlib import Path

from TNTSelf import client

__NAME__ = "Filter Video"
FILTERS = {
    "Bw": "format=gray",
    "Gray": "format=gray",
    "Negative": "negate",
    "Invert": "negate",
    "Blur": "boxblur=8:2",
    "SoftBlur": "gblur=sigma=2",
    "Contrast": "eq=contrast=1.55:saturation=1.12",
    "Bright": "eq=brightness=0.08",
    "Dark": "eq=brightness=-0.10",
    "Saturate": "eq=saturation=1.7",
    "Desaturate": "eq=saturation=0.45",
    "Warm": "colorbalance=rs=0.12:gs=0.03:bs=-0.12",
    "Cool": "colorbalance=rs=-0.10:gs=0.02:bs=0.13",
    "Sepia": "colorchannelmixer=rr=.393:rg=.769:rb=.189:gr=.349:gg=.686:gb=.168:br=.272:bg=.534:bb=.131",
    "Vintage": "eq=saturation=0.72:contrast=0.92:brightness=0.03,colorbalance=rs=0.08:bs=-0.08",
    "Cinematic": "eq=contrast=1.18:saturation=0.85,vignette=PI/5",
    "Sharpen": "unsharp=5:5:1.0:5:5:0.0",
    "Mirror": "hflip",
    "Flip": "vflip",
    "Rotate": "transpose=1",
    "Vignette": "vignette=PI/4",
    "VHS": "noise=alls=12:allf=t+u,eq=saturation=1.25",
    "Sketch": "edgedetect=low=0.08:high=0.25,format=yuv420p",
}
ALIASES = {"BlackWhite": "Bw", "HighContrast": "Contrast", "GrayContrast": "Contrast"}
FILTER_NAMES = "|".join(sorted(FILTERS, key=len, reverse=True))

__INFO__ = {
    "Help": "Apply FFmpeg video effects while preserving audio and streaming compatibility.",
    "Help_fa": "اعمال افکت‌های ویدیویی با FFmpeg همراه با حفظ صدا و سازگاری پخش.",
    "Commands": {
        "{CMD}SV<Filter>": {"Help": "Apply a filter to a replied video.", "Help_fa": "اعمال فیلتر روی ویدیوی ریپلای‌شده.", "Reply": ["Video"], "Vars": sorted(FILTERS)},
        "{CMD}SVFilters": {"Help": "List available video effects.", "Help_fa": "نمایش فهرست افکت‌های ویدیو."},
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

async def _process(source, output, video_filter):
    args = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", source,
        "-map", "0:v:0", "-map", "0:a?", "-vf", video_filter,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", "-max_muxing_queue_size", "1024", output,
    ]
    process = await asyncio.create_subprocess_exec(
        *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    _, stderr = await process.communicate()
    if process.returncode != 0:
        raise RuntimeError(stderr.decode("utf-8", "replace")[-1800:] or "FFmpeg failed")
    if not os.path.isfile(output) or os.path.getsize(output) < 1024:
        raise RuntimeError("FFmpeg produced an empty video")

async def _apply(event, requested):
    mode = ALIASES.get(requested, requested)
    video_filter = FILTERS.get(mode)
    if not video_filter:
        return await event.edit("❌ افکت پیدا نشد؛ SVFilters را بزن." if _fa(event) else "❌ Filter not found; use SVFilters.")
    reply = getattr(event, "reply_message", None)
    if not reply or not getattr(reply, "video", None):
        return await event.edit("⚠️ به یک ویدیو ریپلای کن." if _fa(event) else "⚠️ Reply to a video first.")
    media = getattr(reply, "file", None)
    size = getattr(media, "size", 0) or 0
    if size and size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    token = secrets.token_hex(6)
    source = output = None
    await event.edit("⬇️ در حال دریافت ویدیو..." if _fa(event) else "⬇️ Downloading video...")
    try:
        source = await reply.download_media(file=str(Path(event.client.PATH) / f"vf-{token}-input"))
        if not source:
            raise RuntimeError("Video download failed")
        await event.edit(("🎬 در حال اعمال افکت " if _fa(event) else "🎬 Applying ") + mode + "...")
        output = str(Path(event.client.PATH) / f"vf-{token}-output.mp4")
        await _process(source, output, video_filter)
        caption = (f"🎞 افکت {mode} با موفقیت اعمال شد." if _fa(event) else f"🎞 {mode} effect applied successfully.")
        upload = await event.client.upload_file(output, progress_callback=event.progress(upload=True))
        await event.client.send_file(event.chat_id, upload, caption=caption, supports_streaming=True)
        await event.delete()
    except Exception as exc:
        client.LOGS.exception("Video filter %s failed", mode)
        await event.edit(("❌ پردازش ویدیو ناموفق بود: " if _fa(event) else "❌ Video processing failed: ") + str(exc)[:500])
    finally:
        for path in (source, output):
            if path and os.path.isfile(path):
                try:
                    os.remove(path)
                except OSError:
                    pass

@client.Command(command=r"SV(" + FILTER_NAMES + r")")
async def editvideo(event):
    await _apply(event, event.pattern_match.group(1))

@client.Command(command=r"SVFilters")
async def list_video_filters(event):
    fa = _fa(event)
    title = "🎞 **فیلترهای ویدیو**" if fa else "🎞 **Video filters**"
    await event.edit(title + "\n\n" + "\n".join(f"• {name}" for name in FILTERS) + (
        "\n\nنمونه: SVVintage" if fa else "\n\nExample: SVVintage"
    ))
