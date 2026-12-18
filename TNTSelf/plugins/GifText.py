import asyncio
import json
import os
import secrets
import shlex
import textwrap

from PIL import Image, ImageDraw, ImageFont

from TNTSelf import client
from TNTSelf.compat import Button

__NAME__ = "Gif Text"
__INFO__ = {
    "Help": "To Add Text On Telegram Gifs With Glass Buttons For Size, Position And Color!",
    "Commands": {
        "{CMD}GifText <Text>": {
            "Help": "To Open The Gif Text Panel, Then Choose Size, Position, Color And Box",
            "Input": {
                "<Text>": "The Text To Draw On The Gif ( Multi-Line Is Supported )"
            },
            "Reply": ["Gif"],
            "Note": "Tap the glass buttons to change the size, the 3x3 position, the color and the text box. Press Apply to get the new gif."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "panel": "**{STR} Gif Text Panel**\n\n**{STR} Text:** ( `{}` )\n**{STR} Size:** ( `{}` )  **Position:** ( `{}` )\n**{STR} Color:** ( `{}` )  **Box:** ( `{}` )\n\n**{STR} Choose Your Settings, Then Press Apply:**",
    "empty": "**{STR} Please Write The Text After The Command!**",
    "downloading": "**{STR} Downloading The Gif . . .**",
    "working": "**{STR} Adding The Text To The Gif . . .**",
    "done": "**{STR} The Text Was Added To The Gif!**",
    "failed": "**{STR} Could Not Add The Text:**\n\n`{}`",
    "expired": "This request has expired.",
    "cancel": "**{STR} The Gif Text Request Was Cancelled!**",
}

KEY = "GIFTEXT_JOBS"
SIZES = {"XS": 0.04, "S": 0.06, "M": 0.09, "L": 0.13, "XL": 0.18}
COLORS = {"White": (255, 255, 255), "Black": (0, 0, 0), "Yellow": (255, 221, 0), "Red": (255, 59, 48),
          "Blue": (10, 132, 255), "Green": (52, 199, 89)}
COLOR_ICONS = {"White": "⚪", "Black": "⚫", "Yellow": "🟡", "Red": "🔴", "Blue": "🔵", "Green": "🟢"}
POSITIONS = ["TL", "TC", "TR", "ML", "MC", "MR", "BL", "BC", "BR"]
POSITION_ICONS = {"TL": "↖️", "TC": "⬆️", "TR": "↗️", "ML": "⬅️", "MC": "⏺", "MR": "➡️", "BL": "↙️", "BC": "⬇️", "BR": "↘️"}
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
         "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
         "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"]


def load_font(size):
    for path in FONTS:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def panel(job, token):
    strings = client.getstrings(STRINGS)
    text = job["text"] if len(job["text"]) <= 60 else job["text"][:57] + "..."
    body = strings["panel"].format(text, job["size"], job["pos"], job["color"], "On" if job["box"] else "Off")
    mark = lambda ok, label: f"✅ {label}" if ok else label
    rows = [[Button.inline(mark(job["size"] == name, name), f"GTSet:{token}:size:{name}") for name in SIZES]]
    for i in range(0, 9, 3):
        rows.append([Button.inline(mark(job["pos"] == pos, POSITION_ICONS[pos]), f"GTSet:{token}:pos:{pos}")
                     for pos in POSITIONS[i:i + 3]])
    rows.append([Button.inline(mark(job["color"] == name, COLOR_ICONS[name]), f"GTSet:{token}:color:{name}") for name in COLORS])
    rows.append([Button.inline(f"🔲 Box: {'On' if job['box'] else 'Off'}", f"GTSet:{token}:box:x")])
    rows.append([Button.inline("✅ Apply", f"GTApply:{token}"), Button.inline("❌ Cancel", f"GTCancel:{token}")])
    return body, rows


def make_overlay(width, height, job, path):
    fs = max(10, int(width * SIZES[job["size"]]))
    font = load_font(fs)
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    max_width = int(width * 0.92)
    lines = []
    for raw in job["text"].split("\n"):
        words, current = raw.split(" "), ""
        for word in words:
            trial = (current + " " + word).strip()
            if probe.textlength(trial, font=font) <= max_width or not current:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
    spacing = int(fs * 0.25)
    widths = [probe.textlength(line, font=font) for line in lines]
    block_w = int(max(widths)) if widths else 0
    block_h = len(lines) * fs + (len(lines) - 1) * spacing
    margin = int(width * 0.03)
    vertical, horizontal = job["pos"][0], job["pos"][1]
    x0 = margin if horizontal == "L" else width - margin - block_w if horizontal == "R" else (width - block_w) // 2
    y0 = margin if vertical == "T" else height - margin - block_h if vertical == "B" else (height - block_h) // 2
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    fill = COLORS[job["color"]]
    if job["box"]:
        pad = int(fs * 0.3)
        draw.rounded_rectangle((x0 - pad, y0 - pad, x0 + block_w + pad, y0 + block_h + pad), radius=pad,
                               fill=(0, 0, 0, 150) if job["color"] != "Black" else (255, 255, 255, 170))
    stroke = (0, 0, 0) if sum(fill) > 300 else (255, 255, 255)
    for index, line in enumerate(lines):
        lw = probe.textlength(line, font=font)
        x = x0 if horizontal == "L" else x0 + block_w - lw if horizontal == "R" else x0 + (block_w - lw) / 2
        y = y0 + index * (fs + spacing)
        draw.text((x, y), line, font=font, fill=fill + (255,), stroke_width=0 if job["box"] else max(1, fs // 14),
                  stroke_fill=stroke + (255,))
    image.save(path)


async def render(job):
    probe = await client.functions.runcmd(
        f"ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of json {shlex.quote(job['file'])}")
    stream = json.loads(probe[0])["streams"][0]
    width, height = int(stream["width"]) // 2 * 2, int(stream["height"]) // 2 * 2
    base = os.path.splitext(job["file"])[0]
    overlay, output = base + "-text.png", base + "-text.mp4"
    try:
        await asyncio.to_thread(make_overlay, width, height, job, overlay)
        flt = f"[0:v]scale={width}:{height}[b];[b][1:v]overlay=0:0:format=auto,format=yuv420p"
        cmd = (f"ffmpeg -y -i {shlex.quote(job['file'])} -i {shlex.quote(overlay)} -filter_complex {shlex.quote(flt)} "
               f"-an -c:v libx264 -preset veryfast -movflags +faststart {shlex.quote(output)}")
        _, err = await client.functions.runcmd(cmd)
        if not os.path.exists(output):
            raise RuntimeError((err or "ffmpeg failed")[-150:])
        return output, width, height
    finally:
        if os.path.exists(overlay):
            os.remove(overlay)


def cleanup(job):
    for path in (job.get("file"),):
        if path and os.path.exists(path):
            os.remove(path)


@client.Command(command=r"GifText ([\s\S]+)")
async def giftext(event):
    await event.edit(client.STRINGS["wait"])
    strings = client.getstrings(STRINGS)
    if reply := event.checkReply(["Gif"]):
        return await event.edit(reply)
    text = event.pattern_match.group(1).strip()
    if not text:
        return await event.edit(strings["empty"])
    await event.edit(strings["downloading"])
    token = secrets.token_hex(nbytes=5)
    path = await event.reply_message.download_media(event.client.PATH + f"GifText-{token}.mp4")
    jobs = event.client.DB.get_key(KEY) or {}
    jobs[token] = {"file": path, "chatid": event.chat_id, "text": text, "size": "M", "pos": "BC",
                   "color": "White", "box": False, "reply_to": event.reply_message.id}
    event.client.DB.set_key(KEY, jobs)
    res = await event.client.inline_query(client.bot.me.username, f"GifText:{token}")
    await res[0].click(event.chat_id, reply_to=event.reply_message.id)
    await event.delete()


@client.Inline(pattern=r"GifText\:(.*)")
async def giftext_inline(event):
    token = event.pattern_match.group(1)
    jobs = event.user.DB.get_key(KEY) or {}
    if token not in jobs:
        return
    body, rows = panel(jobs[token], token)
    await event.answer([event.builder.article("TNTSelf - Gif Text", text=body, buttons=rows)])


@client.Callback(data=r"GTSet\:(.*)\:(.*)\:(.*)")
async def giftext_set(event):
    token, field, value = (event.data_match.group(i).decode("utf-8") for i in (1, 2, 3))
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.get(token)
    if not job:
        return await event.answer(client.getstrings(STRINGS)["expired"], alert=True)
    if field == "size" and value in SIZES:
        job["size"] = value
    elif field == "pos" and value in POSITIONS:
        job["pos"] = value
    elif field == "color" and value in COLORS:
        job["color"] = value
    elif field == "box":
        job["box"] = not job["box"]
    else:
        return await event.answer()
    event.user.DB.set_key(KEY, jobs)
    body, rows = panel(job, token)
    await event.edit(text=body, buttons=rows)


@client.Callback(data=r"GTCancel\:(.*)")
async def giftext_cancel(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.pop(token, None)
    if job:
        cleanup(job)
        event.user.DB.set_key(KEY, jobs)
    await event.edit(client.getstrings(STRINGS)["cancel"])


@client.Callback(data=r"GTApply\:(.*)")
async def giftext_apply(event):
    token = event.data_match.group(1).decode("utf-8")
    jobs = event.user.DB.get_key(KEY) or {}
    job = jobs.pop(token, None)
    strings = client.getstrings(STRINGS)
    if not job:
        return await event.answer(strings["expired"], alert=True)
    event.user.DB.set_key(KEY, jobs)
    await event.edit(strings["working"])
    output = None
    try:
        output, width, height = await render(job)
        await event.user.send_animation(job["chatid"], output, caption="", width=width, height=height,
                                        reply_to_message_id=job.get("reply_to"))
        await event.edit(strings["done"])
    except Exception as exc:
        await event.edit(strings["failed"].format(str(exc).replace("`", "'")[:150]))
    finally:
        cleanup(job)
        if output and os.path.exists(output):
            os.remove(output)
