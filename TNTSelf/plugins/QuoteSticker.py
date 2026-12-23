"""Turn a replied message into a styled quote sticker."""

import asyncio
import os
import random
import shutil
import unicodedata
from zoneinfo import ZoneInfo

import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont
from pyrogram.types import ReplyParameters

from TNTSelf import client

__NAME__ = "Quote Sticker"
__INFO__ = {
    "Help": "Make A Stylish Quote Sticker From A Message!",
    "Commands": {
        "{CMD}Q": {"Help": "Reply: make a sticker with your default theme"},
        "{CMD}Q <theme>": {"Help": "Reply: use a theme (or random)"},
        "{CMD}Q <theme> <count>": {"Help": "Reply: quote several messages in a row (up to 8)"},
        "{CMD}QTheme <theme>": {"Help": "Set the default theme"},
        "{CMD}QList": {"Help": "List the themes"},
    },
}
client.HELP.update({__NAME__: __INFO__})

KEY = "QUOTE_THEME"
MAX_COUNT = 8
MAX_CHARS = 900
FONT_DIR = "/usr/share/fonts/truetype/"
REGULAR = [FONT_DIR + "dejavu/DejaVuSans.ttf", FONT_DIR + "liberation/LiberationSans-Regular.ttf"]
BOLD = [FONT_DIR + "dejavu/DejaVuSans-Bold.ttf", FONT_DIR + "liberation/LiberationSans-Bold.ttf"]
NAME_COLORS = ["#ff7b72", "#ffa657", "#e3b341", "#7ee787", "#56d4dd", "#79c0ff", "#d2a8ff", "#ff9bce"]

# bg: list of colors (two or more make a diagonal gradient). name None: a color per sender.
THEMES = {
    "night": {"bg": ["#1b2430"], "text": "#f2f5f8", "name": None, "muted": "#8b98a8"},
    "light": {"bg": ["#ffffff"], "text": "#1c1e21", "name": None, "muted": "#8a8f98"},
    "galaxy": {"bg": ["#2b1055", "#4b2a8a", "#1c4e9a"], "text": "#ffffff", "name": "#ffd6ff", "muted": "#c3b8ee", "stars": True},
    "neon": {"bg": ["#0a0a12"], "text": "#e8fdff", "name": "#00f0ff", "muted": "#7a8a99", "border": "#ff2bd6", "glow": True},
    "sunset": {"bg": ["#ff5f6d", "#ff8a4c", "#ffc371"], "text": "#2b0f14", "name": "#4a0d1f", "muted": "#6e2a2a"},
    "ocean": {"bg": ["#0f2027", "#14596b", "#2c8c99"], "text": "#f0ffff", "name": "#8ff7e8", "muted": "#a9d6da"},
    "rose": {"bg": ["#fff0f5", "#ffd1e1"], "text": "#4a1d2f", "name": "#c2185b", "muted": "#a5657c", "border": "#f48fb1"},
    "gold": {"bg": ["#121212", "#262016"], "text": "#f7ecd0", "name": "#ffd25a", "muted": "#a8946a", "border": "#d4a437"},
    "matrix": {"bg": ["#020b02"], "text": "#39ff6a", "name": "#b6ffc8", "muted": "#1f9e45", "border": "#1f9e45", "lines": True},
    "paper": {"bg": ["#f6ecd2"], "text": "#3b2f20", "name": "#8a3b12", "muted": "#8d7b60", "border": "#c9b58c", "lines": True},
}


def font(paths, size):
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def strip_unsupported(text):
    """The bundled fonts have no color emoji; drop them instead of drawing boxes."""
    return "".join(
        char for char in text
        if ord(char) < 0x1F000 and ord(char) not in (0x200D, 0xFE0F) and unicodedata.category(char) != "Cs"
    ).replace("\t", "  ")


def is_rtl(text):
    for char in text:
        direction = unicodedata.bidirectional(char)
        if direction in ("R", "AL"):
            return True
        if direction == "L":
            return False
    return False


def shape(text, rtl):
    return get_display(arabic_reshaper.reshape(text), base_dir="R" if rtl else "L")


def wrap(text, used_font, width):
    """Return [(visual line, rtl)] that fit in width."""
    lines = []
    for paragraph in text.split("\n"):
        rtl = is_rtl(paragraph)
        current = ""
        for word in paragraph.split(" "):
            candidate = f"{current} {word}" if current else word
            if used_font.getlength(shape(candidate, rtl)) <= width:
                current = candidate
                continue
            if current:
                lines.append((shape(current, rtl), rtl))
            while word and used_font.getlength(shape(word, rtl)) > width:
                cut = len(word) - 1
                while cut > 1 and used_font.getlength(shape(word[:cut], rtl)) > width:
                    cut -= 1
                lines.append((shape(word[:cut], rtl), rtl))
                word = word[cut:]
            current = word
        lines.append((shape(current, rtl), rtl))
    return lines


def single_line(text, used_font, width):
    text = " ".join(text.split())
    rtl = is_rtl(text)
    if used_font.getlength(shape(text, rtl)) > width:
        while text and used_font.getlength(shape(text + "...", rtl)) > width:
            text = text[:-1]
        text += "..."
    return shape(text, rtl)


def gradient(size, colors):
    if len(colors) == 1:
        return Image.new("RGBA", size, colors[0])
    stops = Image.new("RGB", (len(colors), 1))
    for index, color in enumerate(colors):
        stops.putpixel((index, 0), ImageColor.getrgb(color))
    # A diagonal gradient: stretch the stops, rotate, then crop the middle.
    side = int((size[0] ** 2 + size[1] ** 2) ** 0.5) + 2
    band = stops.resize((side, side), Image.BILINEAR).rotate(-35, Image.BILINEAR)
    left, top = (side - size[0]) // 2, (side - size[1]) // 2
    return band.crop((left, top, left + size[0], top + size[1])).convert("RGBA")


def rounded_mask(size, radius):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=255)
    return mask


def circle_avatar(entry, size):
    if entry["avatar"]:
        with Image.open(entry["avatar"]) as source:
            image = source.convert("RGBA").resize((size, size), Image.LANCZOS)
    else:
        color = NAME_COLORS[entry["sender"] % len(NAME_COLORS)]
        image = gradient((size, size), [color, "#3a3f5c"])
        initials = "".join(word[0] for word in entry["name"].split()[:2]) or "?"
        used = font(BOLD, size * 2 // 5)
        ImageDraw.Draw(image).text((size / 2, size / 2), shape(initials, is_rtl(initials)), font=used,
                                   fill="white", anchor="mm")
    image.putalpha(rounded_mask((size, size), size // 2))
    return image


def draw_bubble(entry, theme, first):
    """Render one message bubble (drawn at double resolution)."""
    pad, max_width, min_width = 34, 800, 300
    name_font, text_font = font(BOLD, 40), font(REGULAR, 44)
    small_font, small_bold = font(REGULAR, 30), font(BOLD, 30)
    text = entry["text"]
    if len(text) < 30 and "\n" not in text:
        text_font = font(REGULAR, 58)
    lines = wrap(text, text_font, max_width) if text else []
    line_height = int(text_font.size * 1.45)
    name = single_line(entry["name"], name_font, max_width) if first else ""
    reply = entry["reply"]
    reply_lines = []
    if reply:
        reply_lines = [single_line(reply[0], small_bold, max_width - 30), single_line(reply[1], small_font, max_width - 30)]
    picture = None
    if entry["picture"]:
        with Image.open(entry["picture"]) as source:
            picture = source.convert("RGBA")
        picture.thumbnail((max_width, 520), Image.LANCZOS)

    widths = [min_width, small_font.getlength(entry["time"]) + 120]
    widths += [text_font.getlength(line) for line, _ in lines]
    if name:
        widths.append(name_font.getlength(name))
    if reply_lines:
        widths += [small_bold.getlength(reply_lines[0]) + 30, small_font.getlength(reply_lines[1]) + 30]
    if picture:
        widths.append(picture.width)
    inner = int(min(max_width, max(widths)))
    height = pad * 2 + 36 + line_height * len(lines)
    height += 58 if name else 0
    height += 100 if reply_lines else 0
    height += picture.height + 16 if picture else 0
    size = (inner + pad * 2, height)

    bubble = gradient(size, theme["bg"])
    draw = ImageDraw.Draw(bubble)
    if theme.get("stars"):
        source = random.Random(entry["sender"] + len(text))
        for _ in range(size[0] * size[1] // 5000):
            x, y, radius = source.randrange(size[0]), source.randrange(size[1]), source.choice((1, 1, 2, 3))
            draw.ellipse((x, y, x + radius, y + radius), fill=(255, 255, 255, 190))
    if theme.get("lines"):
        overlay = Image.new("RGBA", size, (0, 0, 0, 0))
        color = ImageColor.getrgb(theme["muted"]) + (50,)
        for y in range(pad, size[1], 26):
            ImageDraw.Draw(overlay).line((0, y, size[0], y), fill=color, width=2)
        bubble = Image.alpha_composite(bubble, overlay)
        draw = ImageDraw.Draw(bubble)

    accent = theme["name"] or NAME_COLORS[entry["sender"] % len(NAME_COLORS)]
    y = pad
    if name:
        rtl = is_rtl(entry["name"])
        draw.text((size[0] - pad if rtl else pad, y), name, font=name_font, fill=accent, anchor="ra" if rtl else "la")
        y += 58
    if reply_lines:
        draw.rounded_rectangle((pad, y, pad + 8, y + 82), 4, fill=accent)
        draw.text((pad + 28, y), reply_lines[0], font=small_bold, fill=accent)
        draw.text((pad + 28, y + 44), reply_lines[1], font=small_font, fill=theme["muted"])
        y += 100
    if picture:
        x = pad + (inner - picture.width) // 2
        mask = Image.composite(picture.getchannel("A"), Image.new("L", picture.size, 0),
                               rounded_mask(picture.size, 24))
        bubble.paste(picture, (x, y), mask)
        y += picture.height + 16
    for line, rtl in lines:
        draw.text((size[0] - pad if rtl else pad, y), line, font=text_font, fill=theme["text"],
                  anchor="ra" if rtl else "la")
        y += line_height
    draw.text((size[0] - pad, size[1] - 22), entry["time"], font=small_font, fill=theme["muted"], anchor="rd")

    bubble.putalpha(rounded_mask(size, 44))
    if theme.get("border"):
        ImageDraw.Draw(bubble).rounded_rectangle((2, 2, size[0] - 3, size[1] - 3), 42, outline=theme["border"], width=5)
    return bubble


def render(entries, theme_name, path):
    theme = THEMES[theme_name]
    avatar_size, gap, margin = 112, 18, 26
    rows, previous = [], None
    for entry in entries:
        first = entry["sender"] != previous
        previous = entry["sender"]
        rows.append((entry, draw_bubble(entry, theme, first), first))
    left = margin + avatar_size + gap
    width = left + max(bubble.width for _, bubble, _ in rows) + margin
    height = margin * 2 + sum(bubble.height + 16 for _, bubble, _ in rows) - 16
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))

    y = margin
    for entry, bubble, first in rows:
        layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        color = theme["border"] if theme.get("glow") else (0, 0, 0, 110)
        offset = 0 if theme.get("glow") else 8
        ImageDraw.Draw(layer).rounded_rectangle(
            (left, y + offset, left + bubble.width, y + bubble.height + offset), 44, fill=color)
        canvas = Image.alpha_composite(canvas, layer.filter(ImageFilter.GaussianBlur(14)))
        canvas.alpha_composite(bubble, (left, y))
        if first:
            canvas.alpha_composite(circle_avatar(entry, avatar_size), (margin, y))
        y += bubble.height + 16

    # Stickers need one side of exactly 512 pixels and the other at most 512.
    scale = 512 / max(canvas.size)
    size = (max(1, min(512, round(canvas.width * scale))), max(1, min(512, round(canvas.height * scale))))
    canvas.resize(size, Image.LANCZOS).save(path, "WEBP", quality=95)


# ------------------------------------------------------------------ collecting
def display_name(user):
    return " ".join(part for part in (user.first_name, user.last_name) if part) or "Deleted Account"


def sender_of(message):
    """(id, name, object with a photo or None); forwards keep the original author."""
    origin = getattr(message, "forward_origin", None)
    if origin:
        user = getattr(origin, "sender_user", None)
        chat = getattr(origin, "sender_chat", None) or getattr(origin, "chat", None)
        hidden = getattr(origin, "sender_user_name", None)
        if user:
            return user.id, display_name(user), user
        if chat:
            return abs(chat.id), chat.title or "Channel", chat
        if hidden:
            return sum(map(ord, hidden)), hidden, None
    if message.from_user:
        return message.from_user.id, display_name(message.from_user), message.from_user
    chat = message.sender_chat or message.chat
    return abs(chat.id), chat.title or "Chat", chat


def media_label(message):
    return f"[{message.media.value.replace('_', ' ').title()}]" if message.media else ""


async def download(app, file_id, path):
    try:
        return await app.download_media(file_id, file_name=path)
    except Exception as error:
        client.LOGS.debug("Quote media download failed: %s", error)
        return None


async def build_entry(app, message, folder, avatars):
    sender, name, source = sender_of(message)
    if sender not in avatars:
        photo = getattr(source, "photo", None)
        avatars[sender] = await download(app, photo.big_file_id, f"{folder}avatar_{sender}.jpg") if photo else None
    picture = None
    if message.photo:
        picture = await download(app, message.photo.file_id, f"{folder}{message.id}.jpg")
    elif message.sticker and not (message.sticker.is_animated or message.sticker.is_video):
        picture = await download(app, message.sticker.file_id, f"{folder}{message.id}.webp")
    text = strip_unsupported(message.text or message.caption or "").strip()
    if not text and not picture:
        text = media_label(message) or "..."
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + "..."
    reply = None
    original = message.reply_to_message
    # Forum topic messages "reply" to the topic service message; skip those.
    if original and not original.service:
        preview = strip_unsupported(original.text or original.caption or media_label(original)) or "..."
        reply = (strip_unsupported(sender_of(original)[1]) or "User", preview[:120])
    return {
        "sender": sender,
        "name": strip_unsupported(name).strip() or "User",
        "avatar": avatars[sender],
        "text": text,
        "picture": picture,
        "reply": reply,
        "time": message.date.astimezone(ZoneInfo("Asia/Tehran")).strftime("%H:%M") if message.date else "",
    }


# ------------------------------------------------------------------ commands
@client.Command(command=r"Q(?:\s+(\w+))?(?:\s+(\w+))?")
async def quote(event):
    if not event.is_reply or not event.reply_message:
        return await event.edit("**• Reply to a message:** `.Q <theme> <count>`")
    app = event.client
    theme, count = app.DB.get_key(KEY) or "night", 1
    for argument in (event.pattern_match.group(1), event.pattern_match.group(2)):
        if not argument:
            continue
        argument = argument.lower()
        if argument.isdigit():
            count = max(1, min(MAX_COUNT, int(argument)))
        elif argument == "random" or argument in THEMES:
            theme = argument
        else:
            return await event.edit(f"**• Unknown theme:** `{argument}` (see `.QList`)")
    if theme == "random" or theme not in THEMES:
        theme = random.choice(list(THEMES))
    await event.edit(client.STRINGS["wait"])
    folder = f"{app.PATH}quote/{event.chat_id}_{event.id}/"
    os.makedirs(folder, exist_ok=True)
    try:
        first = event.reply_message
        messages = [await app.get_messages(event.chat_id, ids=first.id)]
        if count > 1:
            # Message ids can have gaps, so look a bit further than needed.
            ids = list(range(first.id + 1, min(first.id + count * 5, event.id)))
            if ids:
                following = await app.get_messages(event.chat_id, ids=ids)
                messages += [
                    message for message in following
                    if message and not message.empty and not message.service
                    and message.chat.id == event.chat_id
                ][:count - 1]
        avatars = {}
        entries = [await build_entry(app, message, folder, avatars) for message in messages]
        sticker = folder + "quote.webp"
        await asyncio.to_thread(render, entries, theme, sticker)
        await app.send_sticker(event.chat_id, sticker, reply_parameters=ReplyParameters(message_id=first.id))
        await event.delete()
    finally:
        shutil.rmtree(folder, ignore_errors=True)


@client.Command(command=r"QTheme\s+(\w+)")
async def quote_theme(event):
    theme = event.pattern_match.group(1).lower()
    if theme != "random" and theme not in THEMES:
        return await event.edit("**• Unknown theme, see** `.QList`")
    event.client.DB.set_key(KEY, theme)
    await event.edit(f"**• Default quote theme:** `{theme}`")


@client.Command(command=r"QList")
async def quote_list(event):
    current = event.client.DB.get_key(KEY) or "night"
    names = "\n".join(f"`{name}`" for name in [*THEMES, "random"])
    await event.edit(f"**• Quote themes:**\n\n{names}\n\n**• Default:** `{current}`")
