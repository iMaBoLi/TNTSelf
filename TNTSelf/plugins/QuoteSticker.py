"""Turn a replied message into a styled quote sticker.

Every script and emoji is supported: each character is drawn with the first installed font
that has it, right-to-left text is ordered here and shaped by libraqm, color emoji come from
Noto Color Emoji and premium emoji from Telegram.
"""

import asyncio
import glob
import os
import random
import shutil
import unicodedata
from functools import lru_cache
from zoneinfo import ZoneInfo

import arabic_reshaper
import regex
from fontTools.ttLib import TTFont
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont, features
from pyrogram import enums
from pyrogram.types import ReplyParameters

from TNTSelf import client

__NAME__ = "Quote Sticker"
__INFO__ = {
    "Help": "To Make A Stylish Quote Sticker From A Message ( All Languages And Emojis )!",
    "Commands": {
        "{CMD}Q": {"Help": "Reply: To Make A Sticker With Your Default Theme"},
        "{CMD}Q <theme>": {"Help": "Reply: To Use A Theme ( Or random )"},
        "{CMD}Q <theme> <count>": {"Help": "Reply: To Quote Several Messages In A Row ( Up To 8 )"},
        "{CMD}QTheme <theme>": {"Help": "To Set The Default Theme"},
        "{CMD}QList": {"Help": "To List The Themes"},
    },
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "reply": "**{STR} Reply To A Message :** `.Q <theme> <count>`",
    "unknown": "**{STR} The Theme** ( `{}` ) **Is Not Available!** ( `.QList` )",
    "failed": "**{STR} Could Not Make The Sticker :** `{}`",
    "set": "**{STR} The Default Quote Theme Was Set To** ( `{}` )",
    "list": "**{STR} The Quote Themes :**\n\n{}\n\n**{STR} Default :** ( `{}` )",
}

KEY = "QUOTE_THEME"
MAX_COUNT = 8
MAX_CHARS = 900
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


# ------------------------------------------------------------------ fonts
RAQM = features.check("raqm")
EMOJI_SIZE = 109  # Noto Color Emoji is a bitmap font with this single size.
EMOJI = regex.compile(r"[\p{Emoji_Presentation}\p{Regional_Indicator}\u20e3]|\p{Emoji}\ufe0f")
# Characters without spaces between words: a line may break after any of them.
BREAKABLE = regex.compile(r"[\p{Han}\p{Hiragana}\p{Katakana}\p{Thai}\p{Lao}\p{Khmer}\p{Myanmar}]")
BIDI_CONTROLS = set("\u200e\u200f\u061c\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
PREFERRED = ("NotoSans-", "NotoSansArabic-", "NotoSansHebrew-", "NotoSansSymbols", "DejaVuSans.",
             "DejaVuSans-Bold.", "NotoSansCJK", "NotoSans", "Noto", "DejaVu", "Liberation")


@lru_cache(maxsize=None)
def installed_fonts(bold):
    """Text fonts, best first."""
    wanted = "Bold" if bold else "Regular"

    def rank(path):
        name = os.path.basename(path)
        mismatch = ("Bold" in name) != bold
        for position, prefix in enumerate(PREFERRED):
            if name.startswith(prefix):
                return mismatch, position, len(name), name
        return mismatch, len(PREFERRED), len(name), name

    found = []
    for path in glob.glob("/usr/share/fonts/**/*.[ot]t[fc]", recursive=True):
        stem = os.path.splitext(os.path.basename(path))[0]
        if "Emoji" in stem or "Mono" in stem:
            continue
        weight = stem.rsplit("-", 1)[-1] if "-" in stem else "Regular"
        if weight in (wanted, "Regular", "Book"):
            found.append(path)
    return sorted(found, key=rank)


@lru_cache(maxsize=None)
def coverage(path):
    try:
        with TTFont(path, fontNumber=0, lazy=True) as info:
            return frozenset(info.getBestCmap() or ())
    except Exception:
        return frozenset()


@lru_cache(maxsize=20000)
def font_for(codes, bold):
    for path in installed_fonts(bold):
        if coverage(path).issuperset(codes):
            return path
    if len(codes) > 1:
        return font_for(codes[:1], bold)
    fonts = installed_fonts(bold)
    return fonts[0] if fonts else None


@lru_cache(maxsize=256)
def load_font(path, size):
    if not path:
        return ImageFont.load_default(size)
    engine = ImageFont.Layout.RAQM if RAQM else ImageFont.Layout.BASIC
    return ImageFont.truetype(path, size, layout_engine=engine)


@lru_cache(maxsize=1)
def emoji_font():
    paths = glob.glob("/usr/share/fonts/**/NotoColorEmoji*.ttf", recursive=True)
    return load_font(paths[0], EMOJI_SIZE) if paths else None


@lru_cache(maxsize=512)
def emoji_image(cluster):
    used = emoji_font()
    if not used:
        return None
    width = int(used.getlength(cluster)) + 40
    image = Image.new("RGBA", (max(width, 160), 200), (0, 0, 0, 0))
    ImageDraw.Draw(image).text((10, 20), cluster, font=used, embedded_color=True)
    box = image.getbbox()
    return image.crop(box) if box else None


# ------------------------------------------------------------------ text layout
def clusters_of(text, custom=None):
    """[(grapheme, custom emoji image or None)]; custom maps a text index to an image."""
    custom = custom or {}
    result = []
    for match in regex.finditer(r"\X", text):
        cluster = match.group()
        image = custom.get(match.start())
        if cluster == "\r\n":
            cluster = "\n"
        elif cluster == "\t":
            cluster = " "
        elif image is None:
            cluster = "".join(char for char in cluster
                              if char == "\n" or (char not in BIDI_CONTROLS and unicodedata.category(char) not in ("Cc", "Cs")))
        if cluster or image is not None:
            result.append((cluster, image))
    while result and result[0][1] is None and not result[0][0].strip():
        result.pop(0)
    while result and result[-1][1] is None and not result[-1][0].strip():
        result.pop()
    return result


def strength(cluster, image):
    # Emoji are neutral, although flags are formally left-to-right letters.
    if image is None and not EMOJI.search(cluster):
        for char in cluster:
            direction = unicodedata.bidirectional(char)
            if direction in ("R", "AL"):
                return "R"
            if direction == "L":
                return "L"
            if direction in ("EN", "AN"):
                return "N"
    return None


def is_rtl(clusters):
    for cluster, image in clusters:
        found = strength(cluster, image)
        if found in ("R", "L"):
            return found == "R"
    return False


def levels_of(clusters, rtl):
    """A compact version of the Unicode bidi algorithm: one embedding level per cluster."""
    base = "R" if rtl else "L"
    kinds, last = [], base
    for cluster, image in clusters:
        kind = strength(cluster, image)
        if kind in ("R", "L"):
            last = kind
        elif kind == "N" and last == "L":
            kind = "L"
        kinds.append(kind)
    following, upcoming = [base] * len(kinds), base
    for index in range(len(kinds) - 1, -1, -1):
        following[index] = upcoming
        if kinds[index]:
            upcoming = "L" if kinds[index] == "L" else "R"
    previous = base
    for index, kind in enumerate(kinds):
        if kind:
            previous = "L" if kind == "L" else "R"
        else:
            kinds[index] = previous if previous == following[index] else base
    return [1 if kind == "R" else 2 if kind == "N" or rtl else 0 for kind in kinds]


class Atom:
    """A measured grapheme: text drawn with one font, or an emoji picture."""

    def __init__(self, cluster, image, level, size, bold, previous):
        self.text, self.level, self.path, self.image = cluster, level, None, None
        if image is None and EMOJI.search(cluster):
            image = emoji_image(cluster)
        if image is not None:
            side = int(size * 1.15)
            width = max(1, round(image.width * side / max(1, image.height)))
            self.image = image.resize((width, side), Image.LANCZOS)
            self.width = width + 2
            return
        codes = tuple(ord(char) for char in cluster if unicodedata.category(char) not in ("Cf", "Mn"))
        # Spaces and punctuation stay in the neighbour's font so shaping is not broken apart.
        if previous and coverage(previous).issuperset(codes) and not any(char.isalpha() for char in cluster):
            self.path = previous
        else:
            self.path = font_for(codes, bold) if codes else previous or font_for((32,), bold)
        self.width = load_font(self.path, size).getlength(cluster)


def atoms_of(clusters, rtl, size, bold):
    atoms, previous = [], None
    for (cluster, image), level in zip(clusters, levels_of(clusters, rtl)):
        atom = Atom(cluster, image, level, size, bold, previous)
        previous = atom.path or previous
        atoms.append(atom)
    return atoms


def shaped(text, level):
    """Keyword arguments and text for drawing one run."""
    if RAQM:
        return text, {"direction": "rtl" if level % 2 else "ltr"}
    if level % 2:
        return arabic_reshaper.reshape(text)[::-1], {}
    return text, {}


def runs_of(atoms, size):
    """Merge atoms into runs and put the runs in visual (left to right) order."""
    runs = []
    for atom in atoms:
        last = runs[-1] if runs else None
        if atom.image is None and last and last["image"] is None and (last["path"], last["level"]) == (atom.path, atom.level):
            last["text"] += atom.text
        else:
            runs.append({"text": atom.text, "path": atom.path, "level": atom.level, "image": atom.image,
                         "width": atom.width})
    for run in runs:
        if run["image"] is None:
            text, options = shaped(run["text"], run["level"])
            run["width"] = load_font(run["path"], size).getlength(text, **options)
    for level in range(max((run["level"] for run in runs), default=0), 0, -1):
        start = 0
        while start < len(runs):
            end = start
            while end < len(runs) and runs[end]["level"] >= level:
                end += 1
            runs[start:end] = runs[start:end][::-1]
            start = max(end, start + 1)
    return runs


def make_line(atoms, rtl, size):
    while atoms and atoms[-1].image is None and atoms[-1].text == " ":
        atoms = atoms[:-1]
    runs = runs_of(atoms, size)
    return {"runs": runs, "rtl": rtl, "width": sum(run["width"] for run in runs)}


def wrap(clusters, size, width, bold=False):
    """Split clusters into drawable lines that fit in width."""
    paragraphs = [[]]
    for cluster, image in clusters:
        if cluster == "\n" and image is None:
            paragraphs.append([])
        else:
            paragraphs[-1].append((cluster, image))
    lines = []
    for paragraph in paragraphs:
        rtl = is_rtl(paragraph)
        words, word = [], []
        for atom in atoms_of(paragraph, rtl, size, bold):
            word.append(atom)
            if atom.image is not None or atom.text == " " or BREAKABLE.match(atom.text):
                words.append(word)
                word = []
        if word:
            words.append(word)
        current, used = [], 0
        for word in words:
            length = make_line(word, rtl, size)["width"]  # shaped width, joined letters are narrower
            space = sum(atom.width for atom in word if atom.text == " ")
            if current and used + length > width:
                lines.append(make_line(current, rtl, size))
                current, used = [], 0
            if used + length + space <= width:
                current += word
                used += length + space
                continue
            for atom in word:
                # A single word wider than the bubble is cut between graphemes.
                if current and used + atom.width > width and atom.text != " ":
                    lines.append(make_line(current, rtl, size))
                    current, used = [], 0
                current.append(atom)
                used += atom.width
        lines.append(make_line(current, rtl, size))
    return lines


def single_line(clusters, size, width, bold=False):
    clusters = [(" " if cluster == "\n" else cluster, image) for cluster, image in clusters]
    rtl = is_rtl(clusters)
    atoms = atoms_of(clusters, rtl, size, bold)
    if make_line(atoms, rtl, size)["width"] > width:
        dots = atoms_of([("\u2026", None)], rtl, size, bold)
        dots[0].level = 1 if rtl else 0
        while atoms and make_line(atoms + dots, rtl, size)["width"] > width:
            atoms.pop()
        atoms += dots
    return make_line(atoms, rtl, size)


def draw_line(image, x, y, line, size, color):
    """Draw a line with its left edge at x and its top at y."""
    draw = ImageDraw.Draw(image)
    baseline = y + int(size * 1.05)
    for run in line["runs"]:
        if run["image"] is not None:
            image.alpha_composite(run["image"], (int(x) + 1, max(0, baseline - int(size * 0.95))))
        else:
            text, options = shaped(run["text"], run["level"])
            draw.text((x, baseline), text, font=load_font(run["path"], size), fill=color, anchor="ls", **options)
        x += run["width"]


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
        words, current = [], []
        for cluster, _ in entry["name"] + [(" ", None)]:
            if cluster.strip():
                current.append(cluster)
            elif current:
                words.append(current)
                current = []
        initials = [(word[0], None) for word in words[:2]] or [("?", None)]
        line = single_line(initials, size * 2 // 5, size, bold=True)
        draw_line(image, (size - line["width"]) / 2, (size - size * 2 // 5 * 1.4) / 2, line, size * 2 // 5, "white")
    image.putalpha(rounded_mask((size, size), size // 2))
    return image


def draw_bubble(entry, theme, first):
    """Render one message bubble (drawn at double resolution)."""
    pad, max_width, min_width = 34, 800, 300
    name_size, small_size = 40, 30
    clusters = entry["text"]
    short = len(clusters) < 30 and all(cluster != "\n" for cluster, _ in clusters)
    text_size = 58 if short else 44
    lines = wrap(clusters, text_size, max_width) if clusters else []
    line_height = int(text_size * 1.5)
    name = single_line(entry["name"], name_size, max_width, bold=True) if first else None
    reply = entry["reply"]
    reply_lines = []
    if reply:
        reply_lines = [single_line(reply[0], small_size, max_width - 30, bold=True),
                       single_line(reply[1], small_size, max_width - 30)]
    picture = None
    if entry["picture"]:
        with Image.open(entry["picture"]) as source:
            picture = source.convert("RGBA")
        picture.thumbnail((max_width, 520), Image.LANCZOS)

    clock = single_line(clusters_of(entry["time"]), small_size, max_width)
    widths = [min_width, clock["width"] + 120]
    widths += [line["width"] for line in lines]
    if name:
        widths.append(name["width"])
    widths += [line["width"] + 30 for line in reply_lines]
    if picture:
        widths.append(picture.width)
    inner = int(min(max_width, max(widths))) + 2
    height = pad * 2 + 40 + line_height * len(lines)
    height += 62 if name else 0
    height += 100 if reply_lines else 0
    height += picture.height + 16 if picture else 0
    size = (inner + pad * 2, height)

    bubble = gradient(size, theme["bg"])
    draw = ImageDraw.Draw(bubble)
    if theme.get("stars"):
        source = random.Random(entry["sender"] + len(clusters))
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
        draw_line(bubble, size[0] - pad - name["width"] if name["rtl"] else pad, y, name, name_size, accent)
        y += 62
    if reply_lines:
        draw.rounded_rectangle((pad, y, pad + 8, y + 86), 4, fill=accent)
        draw_line(bubble, pad + 28, y, reply_lines[0], small_size, accent)
        draw_line(bubble, pad + 28, y + 44, reply_lines[1], small_size, theme["muted"])
        y += 100
    if picture:
        x = pad + (inner - picture.width) // 2
        mask = Image.composite(picture.getchannel("A"), Image.new("L", picture.size, 0),
                               rounded_mask(picture.size, 24))
        bubble.paste(picture, (x, y), mask)
        y += picture.height + 16
    for line in lines:
        draw_line(bubble, size[0] - pad - line["width"] if line["rtl"] else pad, y, line, text_size, theme["text"])
        y += line_height
    draw_line(bubble, size[0] - pad - clock["width"], size[1] - 56, clock, small_size, theme["muted"])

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


async def custom_emojis(app, text, entities, folder):
    """{text index: image} for the premium emoji of a message."""
    wanted = [entity for entity in entities or []
              if entity.type == enums.MessageEntityType.CUSTOM_EMOJI and entity.custom_emoji_id]
    if not wanted:
        return {}
    images = {}
    try:
        ids = list(dict.fromkeys(entity.custom_emoji_id for entity in wanted))[:200]
        for sticker in await app.get_custom_emoji_stickers(ids):
            moving = sticker.is_animated or sticker.is_video
            file_id = (sticker.thumbs[-1].file_id if sticker.thumbs else None) if moving else sticker.file_id
            if not file_id:
                continue
            path = await download(app, file_id, f"{folder}emoji_{sticker.custom_emoji_id}")
            if path:
                with Image.open(path) as source:
                    images[sticker.custom_emoji_id] = source.convert("RGBA")
    except Exception as error:
        # The normal emoji in the text is drawn instead.
        client.LOGS.debug("Quote custom emoji failed: %s", error)
    # Telegram counts offsets in UTF-16 units.
    encoded = text.encode("utf-16-le")
    return {
        len(encoded[:entity.offset * 2].decode("utf-16-le", "ignore")): images[entity.custom_emoji_id]
        for entity in wanted if entity.custom_emoji_id in images
    }


async def message_clusters(app, message, folder):
    text = str(message.text or message.caption or "")
    entities = message.entities if message.text else message.caption_entities
    return clusters_of(text, await custom_emojis(app, text, entities, folder))


async def build_entry(app, message, folder, avatars):
    sender, name, source = sender_of(message)
    if sender not in avatars:
        photo = getattr(source, "photo", None)
        avatars[sender] = await download(app, photo.big_file_id, f"{folder}avatar_{sender}.jpg") if photo else None
    picture = None
    sticker = message.sticker
    if message.photo:
        picture = await download(app, message.photo.file_id, f"{folder}{message.id}.jpg")
    elif sticker and not (sticker.is_animated or sticker.is_video):
        picture = await download(app, sticker.file_id, f"{folder}{message.id}.webp")
    elif sticker and sticker.thumbs:
        picture = await download(app, sticker.thumbs[-1].file_id, f"{folder}{message.id}.jpg")
    text = await message_clusters(app, message, folder)
    if not text and not picture:
        text = clusters_of(media_label(message) or "...")
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + [("\u2026", None)]
    reply = None
    original = message.reply_to_message
    # Forum topic messages "reply" to the topic service message; skip those.
    if original and not original.service:
        preview = await message_clusters(app, original, folder) or clusters_of(media_label(original) or "...")
        reply = (clusters_of(sender_of(original)[1]) or clusters_of("User"), preview[:120])
    return {
        "sender": sender,
        "name": clusters_of(name) or clusters_of("User"),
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
        return await event.edit(client.getstrings(STRINGS)["reply"])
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
            return await event.edit(client.getstrings(STRINGS)["unknown"].format(argument))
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
    except Exception as error:
        client.LOGS.warning("Quote sticker failed: %s", error)
        await event.edit(client.getstrings(STRINGS)["failed"].format(str(error)[:300]))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


@client.Command(command=r"QTheme\s+(\w+)")
async def quote_theme(event):
    theme = event.pattern_match.group(1).lower()
    if theme != "random" and theme not in THEMES:
        return await event.edit(client.getstrings(STRINGS)["unknown"].format(theme))
    event.client.DB.set_key(KEY, theme)
    await event.edit(client.getstrings(STRINGS)["set"].format(theme))


@client.Command(command=r"QList")
async def quote_list(event):
    current = event.client.DB.get_key(KEY) or "night"
    names = "\n".join(f"**{client.STR} -** `{name}`" for name in [*THEMES, "random"])
    await event.edit(client.getstrings(STRINGS)["list"].format(names, current))
