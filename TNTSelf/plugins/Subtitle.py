import asyncio
import os
import secrets

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions import speechtools as st

__NAME__ = "Subtitle"
__INFO__ = {
    "Help": "Burn Subtitles Under A Video For Free: Speech Is Recognised Automatically, Optionally Translated, And Styled With A Glass Button Panel (Themes, Size, Position, Languages).",
    "Commands": {
        "{CMD}Sub [Lang]": {
            "Help": "Open The Subtitle Panel For The Replied Video. Pick A Theme And Settings With The Buttons, Then Press Apply (As Many Times As You Like).",
            "Input": {"[Lang]": "Spoken Language Of The Video: Fa En Ar Tr Ru De Fr Es ... (Default: ToTextLang)"},
            "Reply": ["Video"],
        },
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "panel": ("**{STR} Subtitle Studio**\n\n**{STR} Theme:** `{}`\n**{STR} Size:** `{}`   **Position:** `{}`\n"
              "**{STR} Spoken Language:** `{}`\n**{STR} Translate To:** `{}`   **Both Languages:** `{}`\n"
              "**{STR} Bold:** `{}`   **Send .srt Too:** `{}`\n\n__Choose The Style, Then Press Apply.__"),
    "expired": "This Panel Expired. Send The Command Again.",
    "working": "Working On It ...",
    "cancel": "**{STR} Subtitle Panel Closed.**",
    "badvideo": "**{STR} Reply To A Video First.**",
    "toolong": "**{STR} The Video Is Too Long (Max {} Minutes).**",
    "toolarge": "**{STR} The File Is Too Large (Max {}MB).**",
    "recognizing": "**{STR} Recognizing Speech** ( `{}` ) **...** `{}/{}`",
    "translating": "**{STR} Translating To** ( `{}` ) **...**",
    "burning": "**{STR} Burning The Subtitles Into The Video ...**",
    "none": "**{STR} No Speech Was Recognized.** Pick The Right Spoken Language In The Panel And Press Apply Again.",
    "failed": "**{STR} Subtitle Failed:**\n\n`{}`",
    "done": "**{STR} Subtitles Added** ( `{}` )",
    "busy": "This Video Is Already Being Processed.",
}

KEY = "SUB_JOBS"
FONT = "DejaVu Sans"
SIZES = {"S": 0.036, "M": 0.05, "L": 0.066, "XL": 0.085}
POSITIONS = {"bottom": ("⬇️ Bottom", 2), "middle": ("⏺ Middle", 5), "top": ("⬆️ Top", 8)}
SOURCES = ["fa", "en", "ar", "tr", "ru", "de", "fr", "es"]
TARGETS = ["off", "fa", "en", "ar", "tr", "ru", "de", "fr", "es", "ja", "ko", "zh"]
MAX_MINUTES = st.MAX_SECONDS // 60

# colours are ASS &HAABBGGRR (alpha 00 = opaque, FF = transparent)
THEMES = {
    "classic": {"icon": "⚪ Classic", "primary": "&H00FFFFFF", "outline_c": "&H00000000", "back": "&H80000000", "bs": 1, "outline": 0.07, "shadow": 0.03, "tags": ""},
    "yellow": {"icon": "🟡 Yellow", "primary": "&H0000FFFF", "outline_c": "&H00000000", "back": "&H80000000", "bs": 1, "outline": 0.07, "shadow": 0.03, "tags": ""},
    "neon": {"icon": "💠 Neon", "primary": "&H00FFFF00", "outline_c": "&H00FF00FF", "back": "&H00000000", "bs": 1, "outline": 0.06, "shadow": 0.0, "tags": "\\blur2"},
    "fire": {"icon": "🔥 Fire", "primary": "&H0000A5FF", "outline_c": "&H00000080", "back": "&H80000000", "bs": 1, "outline": 0.07, "shadow": 0.04, "tags": ""},
    "minimal": {"icon": "✨ Minimal", "primary": "&H00FFFFFF", "outline_c": "&H40000000", "back": "&H60000000", "bs": 1, "outline": 0.025, "shadow": 0.06, "tags": ""},
    "box": {"icon": "⬛ Box", "primary": "&H00FFFFFF", "outline_c": "&H00000000", "back": "&H00000000", "bs": 3, "outline": 0.2, "shadow": 0.0, "tags": ""},
    "glass": {"icon": "🪟 Glass", "primary": "&H00FFFFFF", "outline_c": "&H78000000", "back": "&H78000000", "bs": 3, "outline": 0.2, "shadow": 0.0, "tags": ""},
}
THEME_ORDER = list(THEMES)


def default_opts(source="fa"):
    return {"theme": "classic", "size": "M", "pos": "bottom", "source": source, "target": "off", "dual": False, "bold": True, "srt": False}


# ---- ASS rendering ---------------------------------------------------------------------
def ass_time(seconds):
    cs = int(round(max(0.0, seconds) * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def clean(text):
    return " ".join(str(text).replace("{", "(").replace("}", ")").replace("\\", " ").split())


def build_ass(cues, opts, width, height):
    """cues: [{'start', 'end', 'lines': [main text, optional second text]}] -> ASS document text."""
    theme = THEMES[opts["theme"]]
    size = max(14, round(height * SIZES[opts["size"]]))
    align = POSITIONS[opts["pos"]][1]
    outline = round(size * theme["outline"], 1)
    shadow = round(size * theme["shadow"], 1)
    margin_v = round(height * 0.06)
    margin_h = round(width * 0.05)
    per_line = max(12, int(width * 0.9 / (size * 0.52)))
    style = (f"Style: Default,{FONT},{size},{theme['primary']},{theme['primary']},{theme['outline_c']},{theme['back']},"
             f"{-1 if opts['bold'] else 0},0,0,0,100,100,0,0,{theme['bs']},{outline},{shadow},{align},{margin_h},{margin_h},{margin_v},1")
    head = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {width}\nPlayResY: {height}\nWrapStyle: 0\nScaledBorderAndShadow: Yes\n\n"
            "[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,"
            "StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
            f"{style}\n\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    rows = []
    for cue in cues:
        parts = []
        for index, text in enumerate(cue["lines"]):
            text = clean(text)
            if not text:
                continue
            wrapped = "\\N".join(st.wrap(text, per_line if index == 0 else int(per_line * 1.25))[:3])
            parts.append(wrapped if index == 0 else "{\\fs%d}%s" % (round(size * 0.78), wrapped))
        if parts:
            tags = "{" + theme["tags"] + "}" if theme["tags"] else ""
            rows.append(f"Dialogue: 0,{ass_time(cue['start'])},{ass_time(cue['end'])},Default,,0,0,0,,{tags}" + "\\N".join(parts))
    return head + "\n".join(rows) + "\n"


def make_cues(segments, translated, opts):
    """Pair original and translated text, and stop each cue before the next one starts."""
    cues = []
    for index, seg in enumerate(segments):
        end = seg["end"] + 0.2
        if index + 1 < len(segments):
            end = min(end, segments[index + 1]["start"] - 0.02)
        end = max(end, seg["start"] + 0.6)
        if translated:
            second = translated[index]
            lines = [second, seg["text"]] if opts["dual"] else [second]
        else:
            lines = [seg["text"]]
        cues.append({"start": seg["start"], "end": end, "lines": lines})
    return cues


def filter_path(path):
    return path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


async def burn(source, ass_path, output, width, height, preview_at=None):
    even = "scale=trunc(iw/2)*2:trunc(ih/2)*2"
    vf = f"{even},ass='{filter_path(ass_path)}'"
    if preview_at is not None:
        await st.ffmpeg("-ss", f"{preview_at:.2f}", "-i", source, "-frames:v", "1", "-vf", vf, "-q:v", "3", output, timeout=120)
    else:
        await st.ffmpeg("-i", source, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                        "-c:a", "copy", "-movflags", "+faststart", output, timeout=3600)
    if not os.path.isfile(output) or os.path.getsize(output) < 500:
        raise RuntimeError("ffmpeg Produced An Empty File")


# ---- panel -----------------------------------------------------------------------------
def panel(job, token):
    o = job["opts"]
    yn = lambda v: "On" if v else "Off"
    body = client.getstrings(STRINGS)["panel"].format(
        o["theme"], o["size"], o["pos"], o["source"], "-" if o["target"] == "off" else o["target"],
        yn(o["dual"] and o["target"] != "off"), yn(o["bold"]), yn(o["srt"]))
    mark = lambda ok, label: f"✅ {label}" if ok else label
    btn = lambda ok, label, field, value: Button.inline(mark(ok, label), f"SBSet:{token}:{field}:{value}")
    sep = lambda: [Button.inline("──────────", f"SBSet:{token}:noop:x")]
    rows = []
    for chunk in (THEME_ORDER[:3], THEME_ORDER[3:5], THEME_ORDER[5:]):
        rows.append([btn(o["theme"] == t, THEMES[t]["icon"], "theme", t) for t in chunk])
    rows.append(sep())
    rows.append([btn(o["size"] == s, s, "size", s) for s in SIZES])
    rows.append([btn(o["pos"] == p, POSITIONS[p][0], "pos", p) for p in POSITIONS])
    rows.append(sep())
    rows.append([Button.inline("🗣 Spoken Language", f"SBSet:{token}:noop:x")])
    for i in range(0, len(SOURCES), 4):
        rows.append([btn(o["source"] == c, c, "source", c) for c in SOURCES[i:i + 4]])
    rows.append([Button.inline("🌐 Translate To", f"SBSet:{token}:noop:x")])
    for i in range(0, len(TARGETS), 4):
        rows.append([btn(o["target"] == c, "🚫 Off" if c == "off" else c, "target", c) for c in TARGETS[i:i + 4]])
    rows.append(sep())
    rows.append([Button.inline(f"🔤 Both Langs: {yn(o['dual'])}", f"SBSet:{token}:dual:x"),
                 Button.inline(f"🅱️ Bold: {yn(o['bold'])}", f"SBSet:{token}:bold:x"),
                 Button.inline(f"📄 .srt: {yn(o['srt'])}", f"SBSet:{token}:srt:x")])
    rows.append([Button.inline("🖼 Preview", f"SBPrev:{token}"), Button.inline("✅ Apply", f"SBApply:{token}"),
                 Button.inline("❌ Close", f"SBCancel:{token}")])
    return body, rows


def _is_video(message):
    if not message:
        return False
    if getattr(message, "video", None) or getattr(message, "video_note", None) or getattr(message, "animation", None):
        return True
    return (getattr(getattr(message, "file", None), "mime_type", "") or "").startswith("video/")


@client.Command(command=r"Sub(?:\s+(\S+))?")
async def sub(event):
    S = client.getstrings(STRINGS)
    await event.edit(client.STRINGS["wait"])
    reply = getattr(event, "reply_message", None)
    if not _is_video(reply):
        return await event.edit(S["badvideo"])
    if (reply.file.size or 0) > st.MAX_MEDIA_MB * 1024 * 1024:
        return await event.edit(S["toolarge"].format(st.MAX_MEDIA_MB))
    source_lang = st.short(event.client.DB.get_key("STT_LANG") or "fa-IR")
    arg = event.pattern_match.group(1)
    if arg and st.lang_code(arg):
        source_lang = st.short(st.lang_code(arg))
    token = secrets.token_hex(5)
    video = None
    try:
        video = await reply.download_media(event.client.PATH + f"Sub-{token}-src", progress_callback=event.progress(download=True))
        info = await st.probe(video)
        if not info["has_video"]:
            raise RuntimeError("The File Has No Video Track.")
        if info["duration"] > st.MAX_SECONDS:
            st.rm(video)
            return await event.edit(S["toolong"].format(MAX_MINUTES))
        jobs = event.client.DB.get_key(KEY) or {}
        for old in list(jobs)[:-4]:
            st.rm(jobs.pop(old, {}).get("file"))
        jobs[token] = {"file": video, "chatid": event.chat_id, "reply_to": reply.id, "opts": default_opts(source_lang),
                       "w": info["width"] + info["width"] % 2, "h": info["height"] + info["height"] % 2,
                       "dur": info["duration"], "segments": {}, "translated": {}}
        event.client.DB.set_key(KEY, jobs)
        res = await event.client.inline_query(client.bot.me.username, f"SubStudio:{token}")
        await res[0].click(event.chat_id, reply_to=reply.id)
        await event.delete()
    except Exception as exc:
        st.rm(video)
        client.LOGS.warning("Sub open failed: %s", str(exc)[:300])
        await event.edit(S["failed"].format((str(exc) or type(exc).__name__)[-300:].replace("`", "'")))


@client.Inline(pattern=r"SubStudio\:(.*)")
async def sub_inline(event):
    token = event.pattern_match.group(1)
    jobs = event.user.DB.get_key(KEY) or {}
    if token not in jobs:
        return
    body, rows = panel(jobs[token], token)
    await event.answer([event.builder.article("TNTSelf - Subtitle Studio", text=body, buttons=rows)])


@client.Callback(data=r"SBSet\:(.*)\:(.*)\:(.*)")
async def sub_set(event):
    token, field, value = (event.data_match.group(i).decode("utf-8") for i in (1, 2, 3))
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.get(token)
    if not job or not os.path.exists(job["file"]):
        return await event.answer(client.getstrings(STRINGS)["expired"], alert=True)
    o = job["opts"]
    if field == "theme" and value in THEMES:
        o["theme"] = value
    elif field == "size" and value in SIZES:
        o["size"] = value
    elif field == "pos" and value in POSITIONS:
        o["pos"] = value
    elif field == "source" and value in SOURCES:
        o["source"] = value
    elif field == "target" and value in TARGETS:
        o["target"] = value
    elif field in ("dual", "bold", "srt"):
        o[field] = not o[field]
    else:
        return await event.answer()
    event.user.DB.set_key(KEY, jobs)
    body, rows = panel(job, token)
    await event.edit(text=body, buttons=rows)


@client.Callback(data=r"SBCancel\:(.*)")
async def sub_cancel(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.pop(token, None)
    if job:
        st.rm(job.get("file"))
        event.user.DB.set_key(KEY, jobs)
    await event.edit(client.getstrings(STRINGS)["cancel"])


@client.Callback(data=r"SBPrev\:(.*)")
async def sub_preview(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.get(token)
    S = client.getstrings(STRINGS)
    if not job or not os.path.exists(job["file"]):
        return await event.answer(S["expired"], alert=True)
    await event.answer(S["working"])
    o = job["opts"]
    segs = job["segments"].get(o["source"])
    if segs:
        trans = job["translated"].get(f"{o['source']}>{o['target']}") if o["target"] != "off" else None
        cues = make_cues(segs, trans, o)
        first = segs[len(segs) // 3]
        at = first["start"] + 0.1
        cues = [dict(cues[len(segs) // 3], start=0, end=3600)]
    else:
        sample = ["Hello, This Is A Subtitle Sample", "Hello, This Is A Subtitle Sample"]
        cues = [{"start": 0, "end": 3600, "lines": sample if o["dual"] or o["target"] == "off" else sample[:1]}]
        at = min(max(job["dur"] * 0.3, 0.0), max(job["dur"] - 0.5, 0.0))
    ass = job["file"] + f".{secrets.token_hex(2)}.ass"
    out = job["file"] + f".{secrets.token_hex(2)}.jpg"
    try:
        await asyncio.to_thread(lambda: open(ass, "w", encoding="utf-8").write(build_ass(cues, o, job["w"], job["h"])))
        await burn(job["file"], ass, out, job["w"], job["h"], preview_at=at)
        await event.user.send_file(job["chatid"], out, caption=f"**֍ Preview** ( `{o['theme']}` )", reply_to=job.get("reply_to"))
    except Exception as exc:
        client.LOGS.warning("Sub preview failed: %s", str(exc)[:300])
        await event.user.send_message(job["chatid"], S["failed"].format((str(exc) or type(exc).__name__)[-300:].replace("`", "'")),
                                      reply_to_message_id=job.get("reply_to"))
    finally:
        st.rm(ass, out)


@client.Callback(data=r"SBApply\:(.*)")
async def sub_apply(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.get(token)
    S = client.getstrings(STRINGS)
    if not job or not os.path.exists(job["file"]):
        return await event.answer(S["expired"], alert=True)
    if token in BUSY:
        return await event.answer(S["busy"], alert=True)
    await event.answer(S["working"])
    BUSY.add(token)
    o = dict(job["opts"])
    folder = os.path.dirname(job["file"]) + os.sep
    ass = out = srt = None
    try:
        async with st.HEAVY:
            lang = st.lang_code(o["source"])

            async def progress(done, total):
                await event.edit(text=S["recognizing"].format(lang, done, total))

            segs = job["segments"].get(o["source"])
            if segs is None:
                await event.edit(text=S["recognizing"].format(lang, 0, "?"))
                segs, _ = await st.transcribe(job["file"], lang, folder, token, progress)
                jobs = event.user.DB.get_key(KEY) or {}
                if token in jobs:
                    jobs[token]["segments"][o["source"]] = segs
                    event.user.DB.set_key(KEY, jobs)
            if not segs:
                return await event.edit(text=S["none"] + "\n\n" + panel(job, token)[0], buttons=panel(job, token)[1])
            translated = None
            if o["target"] != "off":
                tkey = f"{o['source']}>{o['target']}"
                translated = job["translated"].get(tkey)
                if translated is None:
                    await event.edit(text=S["translating"].format(o["target"]))
                    gate = asyncio.Semaphore(5)

                    async def one(seg):
                        async with gate:
                            text, _ = await client.functions.tr_translate(seg["text"], o["target"], o["source"])
                            return (text or "").strip() or seg["text"]

                    translated = list(await asyncio.gather(*(one(seg) for seg in segs)))
                    jobs = event.user.DB.get_key(KEY) or {}
                    if token in jobs:
                        jobs[token]["translated"][tkey] = translated
                        event.user.DB.set_key(KEY, jobs)
            cues = make_cues(segs, translated, o)
            await event.edit(text=S["burning"])
            ass = folder + f"Sub-{token}-{secrets.token_hex(2)}.ass"
            out = folder + f"Sub-{token}-{secrets.token_hex(2)}.mp4"
            await asyncio.to_thread(lambda: open(ass, "w", encoding="utf-8").write(build_ass(cues, o, job["w"], job["h"])))
            await burn(job["file"], ass, out, job["w"], job["h"])
        await event.user.send_file(job["chatid"], out, caption=S["done"].format(o["theme"]), supports_streaming=True,
                                   reply_to=job.get("reply_to"))
        if o["srt"]:
            srt = folder + f"Sub-{token}.srt"
            export = [dict(s, text=(translated[i] if translated else s["text"])) for i, s in enumerate(segs)]
            await asyncio.to_thread(lambda: open(srt, "w", encoding="utf-8").write(st.to_srt(export)))
            await event.user.send_file(job["chatid"], srt, caption="**֍ Subtitle** ( `.srt` )", force_document=True,
                                       reply_to=job.get("reply_to"))
        body, rows = panel(job, token)
        await event.edit(text=body, buttons=rows)
    except Exception as exc:
        client.LOGS.warning("Sub apply failed: %s", str(exc)[:500])
        body, rows = panel(job, token)
        await event.edit(text=S["failed"].format((str(exc) or type(exc).__name__)[-300:].replace("`", "'")) + "\n\n" + body, buttons=rows)
    finally:
        BUSY.discard(token)
        st.rm(ass, out, srt)


BUSY = set()
