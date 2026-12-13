from __future__ import annotations

import asyncio
import os
import re
import secrets
from pathlib import Path

from TNTSelf import client

__NAME__ = "Filter Video"

# Pure video filters (audio is copied through the normal encode path).
FILTERS = {
    # --- tone & colour
    "Bw": "format=gray", "Gray": "format=gray", "Negative": "negate", "Invert": "negate",
    "Contrast": "eq=contrast=1.55:saturation=1.12", "Bright": "eq=brightness=0.08", "Dark": "eq=brightness=-0.10",
    "Saturate": "eq=saturation=1.7", "Desaturate": "eq=saturation=0.45", "Vivid": "eq=contrast=1.15:saturation=1.55:gamma=0.95",
    "Warm": "colorbalance=rs=0.12:gs=0.03:bs=-0.12", "Cool": "colorbalance=rs=-0.10:gs=0.02:bs=0.13",
    "Sepia": "colorchannelmixer=rr=.393:rg=.769:rb=.189:gr=.349:gg=.686:gb=.168:br=.272:bg=.534:bb=.131",
    "Vintage": "eq=saturation=0.72:contrast=0.92:brightness=0.03,colorbalance=rs=0.08:bs=-0.08",
    "Cinematic": "eq=contrast=1.18:saturation=0.85,colorbalance=rs=0.06:bs=-0.05,vignette=PI/5",
    "TealOrange": "colorbalance=rs=0.14:bs=-0.12:rh=0.10:bh=-0.10,colorbalance=gs=-0.02:bm=0.10:rm=-0.06,eq=contrast=1.12:saturation=1.2",
    "Golden": "colorbalance=rs=0.16:gs=0.05:bs=-0.20,eq=brightness=0.03:saturation=1.15",
    "Cyberpunk": "colorbalance=rs=0.10:bs=0.22:gs=-0.10,eq=contrast=1.25:saturation=1.5",
    "Matte": "curves=all='0/0.08 1/0.92',eq=saturation=0.9", "Fade": "curves=all='0/0.12 1/0.88',eq=saturation=0.85",
    "Noir": "format=gray,eq=contrast=1.6,vignette=PI/4", "Pastel": "curves=all='0/0.2 1/0.95',eq=saturation=0.85",
    "Dramatic": "eq=contrast=1.45:saturation=1.1,unsharp=5:5:1.2:5:5:0.0",
    "Sunset": "colorbalance=rs=0.20:gs=-0.02:bs=-0.18:rm=0.08,eq=saturation=1.3",
    "Ocean": "colorbalance=rs=-0.15:bs=0.18:gm=0.04,eq=saturation=1.2",
    "Neon": "edgedetect=mode=colormix:high=0,eq=saturation=2",
    "Lomo": "curves=all='0/0 0.5/0.45 1/1',eq=contrast=1.3:saturation=1.4,vignette=PI/4",
    "Hue": "hue=h=60", "HueShift": "hue=h=180", "Rainbow": "hue='H=2*PI*t/6'",
    "Posterize": "lutyuv=y='bitand(val,224)':u='bitand(val,224)':v='bitand(val,224)'",
    # --- texture & stylise
    "Blur": "boxblur=8:2", "SoftBlur": "gblur=sigma=2", "Dreamy": "gblur=sigma=3,eq=brightness=0.05:saturation=1.2",
    "Sharpen": "unsharp=5:5:1.0:5:5:0.0", "Denoise": "hqdn3d=4:3:6:4.5", "Vignette": "vignette=PI/4",
    "VHS": "noise=alls=12:allf=t+u,eq=saturation=1.25,chromashift=cbh=3:crh=-3",
    "Glitch": "chromashift=crh=6:cbh=-6,noise=alls=8:allf=t",
    "Grain": "noise=alls=18:allf=t+u", "Sketch": "edgedetect=low=0.08:high=0.25,format=yuv420p",
    "Emboss": "convolution='-2 -1 0 -1 1 1 0 1 2:-2 -1 0 -1 1 1 0 1 2:-2 -1 0 -1 1 1 0 1 2:-2 -1 0 -1 1 1 0 1 2:5:5:5:1:128:128:128:128'",
    "Pixel": "scale=iw/16:ih/16:flags=neighbor,scale=iw*16:ih*16:flags=neighbor",
    "Mosaic": "scale=iw/32:ih/32:flags=neighbor,scale=iw*32:ih*32:flags=neighbor",
    "Pulse": "eq=brightness='0.08*sin(2*PI*t)'", "Flicker": "eq=brightness='0.06*sin(30*t)'",
    "Shake": "crop=iw*0.94:ih*0.94:'(iw-ow)/2+(iw-ow)/2*sin(18*t)':'(ih-oh)/2+(ih-oh)/2*cos(21*t)',scale=iw/0.94:ih/0.94",
    "FadeInOut": "fade=t=in:st=0:d=1",
    # --- geometry
    "Mirror": "hflip", "Flip": "vflip", "Rotate": "transpose=1", "RotateLeft": "transpose=2", "Rotate180": "hflip,vflip",
    "MirrorSplit": "crop=iw/2:ih:0:0,split[l][r0];[r0]hflip[r];[l][r]hstack",
    "Zoom": "crop=iw/1.25:ih/1.25,scale=iw*1.25:ih*1.25", "Square": "crop='min(iw,ih)':'min(iw,ih)'",
    "Portrait": "crop='min(iw,ih*9/16)':'min(ih,iw*16/9)',scale=720:1280",
    "Upscale": "scale=iw*2:ih*2:flags=lanczos,unsharp=5:5:0.6", "HD": "scale=-2:720:flags=lanczos",
    "SD": "scale=-2:480:flags=bicubic", "Tiny": "scale=-2:240:flags=bicubic",
    "Stabilize": "deshake",
}
ALIASES = {"BlackWhite": "Bw", "HighContrast": "Contrast", "GrayContrast": "Contrast", "Greyscale": "Gray", "Retro": "Vintage"}
FILTER_NAMES = "|".join(sorted(list(FILTERS) + list(ALIASES), key=len, reverse=True))
GROUPS = {
    "🎨 Color": ["Bw", "Gray", "Negative", "Contrast", "Bright", "Dark", "Saturate", "Desaturate", "Vivid", "Warm", "Cool", "Sepia", "Vintage", "Cinematic", "TealOrange", "Golden", "Cyberpunk", "Matte", "Fade", "Noir", "Pastel", "Dramatic", "Sunset", "Ocean", "Neon", "Lomo", "Hue", "HueShift", "Rainbow", "Posterize"],
    "✨ Style": ["Blur", "SoftBlur", "Dreamy", "Sharpen", "Denoise", "Vignette", "VHS", "Glitch", "Grain", "Sketch", "Emboss", "Pixel", "Mosaic", "Pulse", "Flicker", "Shake", "FadeInOut"],
    "📐 Geometry": ["Mirror", "Flip", "Rotate", "RotateLeft", "Rotate180", "MirrorSplit", "Zoom", "Square", "Portrait", "Upscale", "HD", "SD", "Tiny", "Stabilize"],
}
# Tools that also touch audio / timing: name -> builder(arg) -> (video_filter or None, audio_filter or None, extra ffmpeg args)
SPEEDS = {"0.25", "0.5", "0.75", "1.5", "2", "3", "4"}

__INFO__ = {
    "Help": "Video studio: 60+ FFmpeg effects, speed, reverse, mute, audio boost, GIF export and filter chains. Works on videos, GIFs and round videos.",
    "Help_fa": "استودیو ویدیو: بیش از ۶۰ افکت FFmpeg، تغییر سرعت، معکوس، حذف صدا، تقویت صدا، خروجی GIF و ترکیب فیلتر؛ برای ویدیو، گیف و ویدیو دایره‌ای.",
    "Commands": {
        "{CMD}SV<Filter>": {"Help": "Apply a filter to a replied video.", "Help_fa": "اعمال فیلتر روی ویدیوی ریپلای‌شده.", "Reply": ["Video"], "Vars": sorted(FILTERS)},
        "{CMD}SVChain <A>+<B>": {"Help": "Chain up to 4 filters, e.g. SVChain Vivid+Grain+Vignette.", "Help_fa": "ترکیب حداکثر ۴ فیلتر، مثل SVChain Vivid+Grain+Vignette.", "Reply": ["Video"]},
        "{CMD}SVSpeed <Factor>": {"Help": "Change speed: 0.25 0.5 0.75 1.5 2 3 4 (audio follows).", "Help_fa": "تغییر سرعت: ۰٫۲۵ تا ۴ (صدا هم هماهنگ می‌شود).", "Reply": ["Video"]},
        "{CMD}SVReverse": {"Help": "Play the video backwards (max 60 s).", "Help_fa": "پخش معکوس ویدیو (حداکثر ۶۰ ثانیه).", "Reply": ["Video"]},
        "{CMD}SVMute": {"Help": "Remove the audio track.", "Help_fa": "حذف صدای ویدیو.", "Reply": ["Video"]},
        "{CMD}SVBoost": {"Help": "Boost and normalise audio loudness.", "Help_fa": "تقویت و نرمال‌سازی صدا.", "Reply": ["Video"]},
        "{CMD}SVGif": {"Help": "Convert to an animated GIF (looping MP4, max 30 s).", "Help_fa": "تبدیل به گیف (حداکثر ۳۰ ثانیه).", "Reply": ["Video"]},
        "{CMD}SVFilters": {"Help": "List all video effects.", "Help_fa": "نمایش فهرست افکت‌های ویدیو."},
    },
}
client.HELP.update({__NAME__: __INFO__})
MAX_DURATION_REVERSE = 60


def _fa(event):
    try:
        from TNTSelf.functions.i18n import get_language
        account = getattr(event.client, "user", None) or event.client
        db = getattr(account, "DB", None) or getattr(event.client, "DB", None)
        return get_language("self", account_db=db, global_db=client.DB) == "fa"
    except Exception:
        return False


def _canon(name):
    name = ALIASES.get(name, name)
    for key in FILTERS:
        if key.lower() == name.lower():
            return key
    return None


def _atempo(factor):
    parts = []
    while factor > 2.0:
        parts.append("atempo=2.0")
        factor /= 2.0
    while factor < 0.5:
        parts.append("atempo=0.5")
        factor /= 0.5
    parts.append(f"atempo={factor:.4f}")
    return ",".join(parts)


async def _ffmpeg(source, output, vf=None, af=None, extra=(), audio=True, timeout=900):
    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", source, "-map", "0:v:0"]
    if audio:
        args += ["-map", "0:a?"]
    if vf:
        args += ["-vf", vf]
    if af and audio:
        args += ["-af", af]
    args += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p"]
    args += ["-c:a", "aac", "-b:a", "128k"] if audio else ["-an"]
    args += list(extra) + ["-movflags", "+faststart", "-max_muxing_queue_size", "1024", output]
    # libx264 needs even dimensions; append a safe pad only when the user filter did not already set the size
    process = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    try:
        _, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        process.kill()
        raise RuntimeError("FFmpeg timed out")
    if process.returncode != 0:
        raise RuntimeError(stderr.decode("utf-8", "replace")[-900:] or "FFmpeg failed")
    if not os.path.isfile(output) or os.path.getsize(output) < 1024:
        raise RuntimeError("FFmpeg produced an empty video")


async def _duration(path):
    try:
        process = await asyncio.create_subprocess_exec("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path,
                                                       stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        out, _ = await asyncio.wait_for(process.communicate(), timeout=30)
        return float(out.decode().strip())
    except Exception:
        return 0.0


def _is_video(message):
    if not message:
        return False
    if getattr(message, "video", None) or getattr(message, "gif", None) or getattr(message, "video_note", None):
        return True
    return (getattr(getattr(message, "file", None), "mime_type", "") or "").startswith("video/")


def _even(vf):
    # force even dimensions after any user scale/crop so libx264 never rejects the result
    return f"{vf},scale=trunc(iw/2)*2:trunc(ih/2)*2" if vf else "scale=trunc(iw/2)*2:trunc(ih/2)*2"


async def _job(event, label, builder):
    """builder(source, output, duration) -> awaitable; handles download/upload/cleanup."""
    fa = _fa(event)
    reply = getattr(event, "reply_message", None)
    if not _is_video(reply):
        return await event.edit("⚠️ به یک ویدیو ریپلای کن." if fa else "⚠️ Reply to a video first.")
    size = getattr(getattr(reply, "file", None), "size", 0) or 0
    if size and size > client.MAX_SIZE:
        return await event.edit(client.STRINGS["LargeSize"].format(client.functions.convert_bytes(client.MAX_SIZE)))
    token = secrets.token_hex(6)
    source = output = None
    try:
        await event.edit("⬇️ در حال دریافت ویدیو..." if fa else "⬇️ Downloading video...")
        source = await reply.download_media(file=str(Path(event.client.PATH) / f"vf-{token}-input"))
        if not source:
            raise RuntimeError("Video download failed")
        await event.edit(("🎬 در حال پردازش: " if fa else "🎬 Processing: ") + label + "...")
        output = str(Path(event.client.PATH) / f"vf-{token}-output.mp4")
        await builder(source, output, await _duration(source))
        upload = await event.client.upload_file(output, progress_callback=event.progress(upload=True))
        caption = (f"🎞 {label} با موفقیت اعمال شد." if fa else f"🎞 {label} applied successfully.")
        await event.client.send_file(event.chat_id, upload, caption=caption, supports_streaming=True, reply_to=reply.id)
        await event.delete()
    except Exception as exc:
        client.LOGS.exception("Video job %s failed", label)
        await event.edit(("❌ پردازش ویدیو ناموفق بود: " if fa else "❌ Video processing failed: ") + str(exc)[:500])
    finally:
        for path in (source, output):
            if path and os.path.isfile(path):
                try:
                    os.remove(path)
                except OSError:
                    pass


async def _apply(event, requested):
    mode = _canon(requested)
    if not mode:
        return await event.edit("❌ افکت پیدا نشد؛ SVFilters را بزن." if _fa(event) else "❌ Filter not found; use SVFilters.")
    await _job(event, mode, lambda s, o, d: _ffmpeg(s, o, _even(FILTERS[mode])))


@client.Command(command=r"SV(" + FILTER_NAMES + r")")
async def editvideo(event):
    await _apply(event, event.pattern_match.group(1))


@client.Command(command=r"SVChain\s+([A-Za-z0-9+ ]+)")
async def chainvideo(event):
    fa = _fa(event)
    names = [n for n in re.split(r"[+\s]+", event.pattern_match.group(1).strip()) if n]
    modes = [_canon(n) for n in names]
    if not modes or len(modes) > 4 or None in modes:
        return await event.edit("❌ فیلتر نامعتبر؛ حداکثر ۴ فیلتر." if fa else "❌ Invalid filter; max 4 filters.")
    vf = ",".join(FILTERS[m] for m in modes)
    await _job(event, "+".join(modes), lambda s, o, d: _ffmpeg(s, o, _even(vf)))


@client.Command(command=r"SVSpeed\s+([0-9.]+)")
async def speedvideo(event):
    fa = _fa(event)
    raw = event.pattern_match.group(1)
    try:
        factor = float(raw)
    except ValueError:
        factor = 0
    if not 0.25 <= factor <= 4:
        return await event.edit("❌ سرعت باید بین ۰٫۲۵ و ۴ باشد." if fa else "❌ Speed must be between 0.25 and 4.")
    await _job(event, f"Speed ×{factor:g}", lambda s, o, d: _ffmpeg(s, o, _even(f"setpts=PTS/{factor}"), _atempo(factor)))


@client.Command(command=r"SVReverse")
async def reversevideo(event):
    async def build(s, o, d):
        if d and d > MAX_DURATION_REVERSE:
            raise RuntimeError(f"Video is longer than {MAX_DURATION_REVERSE}s")
        await _ffmpeg(s, o, _even("reverse"), "areverse")
    await _job(event, "Reverse", build)


@client.Command(command=r"SVMute")
async def mutevideo(event):
    await _job(event, "Mute", lambda s, o, d: _ffmpeg(s, o, _even(""), audio=False))


@client.Command(command=r"SVBoost")
async def boostvideo(event):
    await _job(event, "Audio Boost", lambda s, o, d: _ffmpeg(s, o, _even(""), "loudnorm=I=-14:TP=-1.5:LRA=11,volume=1.5"))


@client.Command(command=r"SVGif")
async def gifvideo(event):
    async def build(s, o, d):
        extra = ["-t", "30", "-r", "20"]
        await _ffmpeg(s, o, _even("scale='min(480,iw)':-2:flags=lanczos"), extra=extra, audio=False)
    await _job(event, "GIF", build)


@client.Command(command=r"SVFilters")
async def list_video_filters(event):
    fa = _fa(event)
    lines = ["🎞 **" + ("فیلترهای ویدیو" if fa else "Video filters") + f"** ({len(FILTERS)})", ""]
    for title, names in GROUPS.items():
        lines += [f"**{title}**", " · ".join(names), ""]
    lines += ["⚙️ SVChain A+B · SVSpeed 2 · SVReverse · SVMute · SVBoost · SVGif", "",
              "نمونه: SVVintage" if fa else "Example: SVVintage"]
    await event.edit("\n".join(lines)[:3900])
