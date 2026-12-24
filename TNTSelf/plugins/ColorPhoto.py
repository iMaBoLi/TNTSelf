from TNTSelf import client
from PIL import Image, ImageColor, ImageOps
import asyncio
import os
import secrets

__NAME__ = "Color Photo"
__INFO__ = {
    "Help": "To Add Color Filters To Photo!",
    "Commands": {
        "{CMD}SColor <Color>": {
            "Help": "To Add Color (Shadows Get The Color, Highlights Stay White)",
            "Input": {"<Color>": "Color For Photo"},
            "Reply": ["Photo"],
            "Vars": ["Red", "Blue", "Green", "Yellow", "Purple", "Orange", "Pink", "Gray", "Gold"]
        },
        "{CMD}SColor2 <Color>": {
            "Help": "To Add Color (Highlights Get The Color, Shadows Stay Black)",
            "Input": {"<Color>": "Color For Photo"},
            "Reply": ["Photo"],
            "Vars": ["Red", "Blue", "Green", "Yellow", "Purple", "Orange", "Pink", "Gray", "Gold"]
        },
        "{CMD}SColorHex <Hex> <Hex2>": {
            "Help": "To Make A Duotone With Your Own Colors",
            "Input": {"<Hex>": "Shadow Color Like #1a2b3c", "<Hex2>": "Highlight Color (Optional, Default White)"},
            "Reply": ["Photo"]
        },
        "{CMD}SColorTint <Color> <Strength>": {
            "Help": "To Tint The Photo While Keeping Its Original Colors",
            "Input": {"<Color>": "Color Name Or #hex", "<Strength>": "Percent 1-100 (Default 35)"},
            "Reply": ["Photo"]
        },
        "{CMD}SColorList": {
            "Help": "To See All Color Names"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "color": "**{STR} The Color** ( `{}` ) **Added To Your Photo!**",
    "badcolor": "**{STR} Unknown Color** ( `{}` )**! Use A Name From** `.SColorList` **Or A Hex Like** `#ff8800`**.**",
    "list": "**{STR} Color Names:**\n\n{}\n\n**֍ Or Any Hex:** `#rrggbb`",
    "error": "**{STR} Could Not Edit The Photo:** `{}`",
}

NAMES = {"red": "#e53935", "blue": "#1e88e5", "green": "#43a047", "yellow": "#fdd835", "purple": "#8e24aa", "orange": "#fb8c00",
         "pink": "#ec407a", "gray": "#757575", "gold": "#d4af37", "teal": "#00897b", "cyan": "#00bcd4", "brown": "#6d4c41",
         "navy": "#1a237e", "lime": "#cddc39", "maroon": "#880e4f", "silver": "#bdbdbd"}


def resolve(text):
    """Color name or hex -> '#rrggbb', or None."""
    text = text.strip().lower()
    if text in NAMES:
        return NAMES[text]
    text = text if text.startswith("#") else "#" + text
    try:
        ImageColor.getrgb(text)
        return text if len(text) == 7 else None
    except ValueError:
        return None


def edit_photo(path, output, mode, first, second="#ffffff", strength=35):
    with Image.open(path) as source:
        img = ImageOps.exif_transpose(source).convert("RGB")
    if mode == "tint":
        overlay = Image.new("RGB", img.size, first)
        result = Image.blend(img, overlay, max(1, min(strength, 100)) / 100)
    else:
        gray = ImageOps.autocontrast(img.convert("L"))
        result = ImageOps.colorize(gray, black=first, white=second)
    result.save(output, quality=93)


async def process(event, mode, first, second="#ffffff", strength=35, label=""):
    await event.edit(client.STRINGS["wait"])
    if reply := event.checkReply(["Photo"]):
        return await event.edit(reply)
    photo = newphoto = None
    try:
        photo = await event.reply_message.download_media(event.client.PATH)
        newphoto = event.client.PATH + f"ColorPhoto-{secrets.token_hex(3)}.jpg"
        await asyncio.to_thread(edit_photo, photo, newphoto, mode, first, second, strength)
        await event.client.send_file(event.chat_id, newphoto, caption=client.getstrings(STRINGS)["color"].format(label))
        await event.delete()
    except Exception as exc:
        client.LOGS.exception("Color photo failed")
        await event.edit(client.getstrings(STRINGS)["error"].format(str(exc)[:80]))
    finally:
        for path in (photo, newphoto):
            if path and os.path.exists(path):
                os.remove(path)


@client.Command(command="SColor (Red|Blue|Green|Yellow|Purple|Orange|Pink|Gray|Gold)")
async def colorphoto(event):
    color = event.pattern_match.group(1).title()
    await process(event, "duo", NAMES[color.lower()], "#ffffff", label=color)


@client.Command(command="SColor2 (Red|Blue|Green|Yellow|Purple|Orange|Pink|Gray|Gold)")
async def colorphoto2(event):
    color = event.pattern_match.group(1).title()
    await process(event, "duo", "#000000", NAMES[color.lower()], label=color)


@client.Command(command=r"SColorHex (\S+) ?(\S*)")
async def colorhex(event):
    first = resolve(event.pattern_match.group(1))
    second = resolve(event.pattern_match.group(2) or "white")
    if not first or not second:
        bad = event.pattern_match.group(1) if not first else event.pattern_match.group(2)
        return await event.edit(client.getstrings(STRINGS)["badcolor"].format(bad))
    await process(event, "duo", first, second, label=f"{first} → {second}")


@client.Command(command=r"SColorTint (\S+) ?(\d*)")
async def colortint(event):
    color = resolve(event.pattern_match.group(1))
    if not color:
        return await event.edit(client.getstrings(STRINGS)["badcolor"].format(event.pattern_match.group(1)))
    await process(event, "tint", color, strength=int(event.pattern_match.group(2) or 35), label=event.pattern_match.group(1))


@client.Command(command="SColorList")
async def colorlist(event):
    await event.edit(client.getstrings(STRINGS)["list"].format("\n".join(f"• `{name.title()}` {code}" for name, code in NAMES.items())))
