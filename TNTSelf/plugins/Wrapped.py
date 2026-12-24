"""The year of a chat as one picture: activity charts, friends, words, emojis and records."""
import asyncio
import os
import time
from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import regex
from PIL import Image, ImageDraw

from TNTSelf import client
from TNTSelf.plugins.QuoteSticker import EMOJI, clusters_of, draw_line, gradient, single_line

__NAME__ = "Wrapped"
client.HELP.update({__NAME__: {
    "Help": "The Year Of A Chat As A Beautiful Card.",
    "Commands": {
        "{CMD}Wrapped [Week/Month/Year/Days]": {
            "Help": "To Make The Card Of This Chat (Year By Default).",
            "Note": "Reply To A User To Make The Card Of That User In This Chat."},
        "{CMD}WrappedMe [Period]": {"Help": "The Card Of Only Your Own Messages Here."},
        "{CMD}WrappedText [Period]": {"Help": "The Same Report As Text, With Top Ten Lists."},
        "{CMD}WrappedFull [Period]": {"Help": "To Scan Up To 100,000 Messages Instead Of 20,000."},
        "{CMD}WrappedTheme [Name]": {"Help": "To See Or Set The Card Theme."},
    },
}})

ZONE = ZoneInfo("Asia/Tehran")
THEME_KEY = "WRAPPED_THEME"
THEMES = {
    "Night": (["#141530", "#3b1c5a", "#0f2b46"], "#ffcf5c"),
    "Sunset": (["#42172f", "#a23b4f", "#e8834a"], "#ffe08a"),
    "Ocean": (["#04263b", "#0b5d77", "#127c71"], "#8ff0e0"),
    "Forest": (["#0d2418", "#1f5138", "#3c6b3f"], "#d9f27e"),
    "Candy": (["#4b2a7b", "#b0478f", "#e76f8b"], "#fff0a8"),
    "Gold": (["#1b1406", "#4a360c", "#7c5a12"], "#ffd766"),
    "Black": (["#000000", "#121212", "#000000"], "#5cf2a5"),
}
PERIODS = {"week": 7, "month": 30, "year": 365}
LIMIT, FULL_LIMIT = 20000, 100000
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
STOPWORDS = set("""
the and for you that this with have are was not but all can your from they she him her his its our who what
when how why yes just like will would there here then than them out get got has had been were did does don
im it's i'm ok okay
از به در که را با برای این آن اون اینو اونو من تو ما شما او هم نه بله آره اره یا ولی اما تا اگه اگر چه چی چرا
کی کجا الان دیگه هست نیست است بود شد شده میشه نمیشه کنم کنی کنه کنید کرد کرده یه یک دو خیلی همه هیچ فقط باید
داره دارم داری بعد قبل مثل روی زیر پیش همین همون خب خوب باشه بشه بده بدم میگم میگه گفت گفتم رو و
""".split())


async def collect(event, days, only, limit):
    """Read the history newest first and count everything the card needs."""
    since = time.time() - days * 86400
    data = {"total": 0, "members": Counter(), "names": {}, "hours": Counter(), "weekdays": Counter(),
            "months": Counter(), "dates": Counter(), "words": Counter(), "emojis": Counter(),
            "media": Counter(), "replies": 0, "links": 0, "characters": 0, "longest": 0,
            "night": Counter(), "questions": 0, "limited": False}
    scanned = 0
    async for message in event.client.get_chat_history(event.chat_id):
        stamp = message.date.timestamp()
        if stamp < since:
            break
        scanned += 1
        if scanned % 4000 == 0:
            await event.edit(f"**֍ Reading Messages:** `{scanned}`")
        if scanned >= limit:
            data["limited"] = True
            break
        if message.service or message.id == event.id:
            continue
        sender = message.from_user or message.sender_chat
        if only and (not sender or sender.id != only):
            continue
        when = datetime.fromtimestamp(stamp, ZONE)
        data["total"] += 1
        data["hours"][when.hour] += 1
        data["weekdays"][when.weekday()] += 1
        data["months"][when.strftime("%Y-%m")] += 1
        data["dates"][when.date()] += 1
        if sender:
            data["members"][sender.id] += 1
            data["names"][sender.id] = (getattr(sender, "first_name", None) or getattr(sender, "title", None)
                                        or "Deleted Account")
            if when.hour < 5:
                data["night"][sender.id] += 1
        if message.media:
            data["media"][message.media.value.replace("_", " ").title()] += 1
        if message.sticker and message.sticker.emoji:
            data["emojis"][message.sticker.emoji] += 1
        if message.reply_to_message_id:
            data["replies"] += 1
        text = str(message.text or message.caption or "")
        if not text or text.startswith(client.CMD):
            continue
        data["characters"] += len(text)
        data["longest"] = max(data["longest"], len(text))
        data["links"] += text.count("http://") + text.count("https://")
        data["questions"] += "?" in text or "؟" in text
        for cluster in regex.findall(r"\X", text):
            if EMOJI.search(cluster):
                data["emojis"][cluster] += 1
        for word in regex.findall(r"\p{L}[\p{L}\p{M}\u200c]+", regex.sub(r"https?://\S+|@\w+", " ", text.lower())):
            if len(word) > 2 and word not in STOPWORDS:
                data["words"][word] += 1
    return data


def streak(dates):
    best = run = 0
    previous = None
    for day in sorted(dates):
        run = run + 1 if previous and day - previous == timedelta(days=1) else 1
        best, previous = max(best, run), day
    return best


def records(data):
    hour = data["hours"].most_common(1)[0][0]
    day, count = data["dates"].most_common(1)[0]
    owl = data["night"].most_common(1)
    return [
        ("Busiest Hour", f"{hour:02}:00 - {(hour + 1) % 24:02}:00"),
        ("Busiest Day", f"{day:%Y/%m/%d}  ({count})"),
        ("Favorite Weekday", WEEKDAYS[data["weekdays"].most_common(1)[0][0]]),
        ("Longest Streak", f"{streak(data['dates'])} Days"),
        ("Active Days", str(len(data["dates"]))),
        ("Daily Average", str(round(data["total"] / len(data["dates"])))),
        ("Night Owl", data["names"][owl[0][0]] if owl else "Nobody"),
        ("Longest Message", f"{data['longest']} Letters"),
    ]


def render(path, title, subtitle, data, theme):
    """Draw the 1080x1920 card."""
    colors, accent = THEMES[theme]
    image = gradient((1080, 1920), colors)
    shade = Image.new("RGBA", image.size, (0, 0, 0, 0))
    boxes = ImageDraw.Draw(shade)
    areas = [(40, 250, 1040, 440), (40, 465, 1040, 745), (40, 770, 1040, 1055),
             (40, 1080, 525, 1430), (555, 1080, 1040, 1430), (40, 1455, 1040, 1870)]
    for area in areas:
        boxes.rounded_rectangle(area, 30, fill=(255, 255, 255, 24))
    image.alpha_composite(shade)
    draw = ImageDraw.Draw(image)

    def write(x, y, text, size, color="white", width=960, bold=True, align="left"):
        line = single_line(clusters_of(str(text)), size, width, bold)
        if align == "center":
            x -= line["width"] / 2
        elif align == "right":
            x -= line["width"]
        draw_line(image, x, y, line, size, color)

    def bars(left, top, width, height, values, labels, every=1):
        high = max(values) or 1
        step = width / len(values)
        for index, value in enumerate(values):
            x = left + index * step
            size = max(4, int(height * value / high))
            draw.rounded_rectangle((x + step * 0.15, top + height - size, x + step * 0.85, top + height),
                                   min(8, step * 0.3), fill=accent if value == high else "#ffffffb0")
            if index % every == 0:
                write(x + step / 2, top + height + 8, labels[index], 20, width=int(step * every), align="center")

    write(540, 50, title, 64, width=1000, align="center")
    write(540, 145, subtitle, 34, accent, 1000, align="center")

    for index, (label, value) in enumerate([("Messages", data["total"]), ("Members", len(data["members"])),
                                            ("Media", sum(data["media"].values()))]):
        x = 207 + index * 333
        write(x, 280, f"{value:,}", 66, accent, 320, align="center")
        write(x, 375, label, 30, width=320, align="center")

    write(70, 485, "Activity By Hour", 30, accent)
    bars(70, 540, 940, 150, [data["hours"][hour] for hour in range(24)], [f"{h:02}" for h in range(24)], 3)

    write(70, 790, "Activity By Month", 30, accent)
    months = sorted(data["months"])[-12:]
    bars(70, 845, 940, 155, [data["months"][month] for month in months],
         [datetime.strptime(month, "%Y-%m").strftime("%b") for month in months])

    write(70, 1100, "Top Friends", 30, accent)
    top = data["members"].most_common(5)
    for index, (uid, count) in enumerate(top):
        y = 1155 + index * 53
        write(70, y, f"{index + 1}. {data['names'][uid]}", 30, width=320)
        write(495, y, f"{count:,}", 28, accent, 130, align="right")

    write(585, 1100, "Favorite Words", 30, accent)
    for index, (word, count) in enumerate(data["words"].most_common(5)):
        y = 1155 + index * 53
        write(585, y, word, 30, width=320)
        write(1010, y, f"{count:,}", 28, accent, 130, align="right")

    for index, (emoji, count) in enumerate(data["emojis"].most_common(6)):
        x = 135 + index * 162
        write(x, 1480, emoji, 62, width=150, align="center")
        write(x, 1575, f"{count:,}", 28, accent, 150, align="center")
    for index, (label, value) in enumerate(records(data)):
        x, y = 75 + (index % 2) * 490, 1645 + (index // 2) * 55
        write(x, y, f"{label}:", 27, accent, 240)
        write(x + 250, y, value, 27, width=230)

    write(540, 1878, "TNTSelf Wrapped", 24, "#ffffff90", 600, align="center")
    image.convert("RGB").save(path, "PNG")


def report(title, subtitle, data):
    """The text version with longer lists."""
    def top(counter, names=None):
        rows = [f"`{index}.` {names[key] if names else key} : `{count}`"
                for index, (key, count) in enumerate(counter.most_common(10), 1)]
        return "\n".join(rows) or "None"

    lines = [f"**֍ {title}**", f"**֍ {subtitle}**", "",
             f"**֍ Messages:** `{data['total']}`", f"**֍ Replies:** `{data['replies']}`",
             f"**֍ Questions:** `{data['questions']}`", f"**֍ Links:** `{data['links']}`",
             f"**֍ Letters Typed:** `{data['characters']}`"]
    lines += [f"**֍ {label}:** `{value}`" for label, value in records(data)]
    lines += ["", "**֍ Top Friends:**", top(data["members"], data["names"]),
              "", "**֍ Favorite Words:**", top(data["words"]),
              "", "**֍ Favorite Emojis:**", top(data["emojis"]),
              "", "**֍ Media:**", top(data["media"])]
    return "\n".join(lines)[:4000]


@client.Command(command=r"Wrapped(Me|Text|Full)?(?:\s+(Week|Month|Year|\d+))?", allowedits=False)
async def wrapped(event):
    mode = (event.pattern_match.group(1) or "").lower()
    period = (event.pattern_match.group(2) or "Year").lower()
    days = PERIODS.get(period) or max(1, min(int(period), 3650))
    reply = event.reply_message
    only, who = None, None
    if mode == "me":
        only, who = event.client.me.id, event.client.me.first_name
    elif reply and reply.from_user:
        only, who = reply.from_user.id, reply.from_user.first_name
    data = await collect(event, days, only, FULL_LIMIT if mode == "full" else LIMIT)
    if not data["total"]:
        return await event.edit("**֍ No Message Was Found In This Period.**")
    chat = await event.client.get_chat(event.chat_id)
    name = chat.title or chat.first_name or "This Chat"
    title = f"{who} In {name}" if who else name
    subtitle = f"{'The Year' if days == 365 else f'The Last {days} Days'} Wrapped"
    if data["limited"]:
        subtitle += f" (Last {data['total']:,} Messages)"
    if mode == "text":
        return await event.edit(report(title, subtitle, data))
    await event.edit("**֍ Drawing Your Card...**")
    theme = event.client.DB.get_key(THEME_KEY) or "Night"
    os.makedirs(event.client.PATH, exist_ok=True)
    path = os.path.join(event.client.PATH, f"wrapped_{event.chat_id}_{event.id}.png")
    try:
        await asyncio.to_thread(render, path, title, subtitle, data, theme)
        hour = data["hours"].most_common(1)[0][0]
        caption = (f"**֍ {title}**\n**֍ {subtitle}**\n\n**֍ Messages:** `{data['total']:,}`\n"
                   f"**֍ Busiest Hour:** `{hour:02}:00`\n**֍ Longest Streak:** `{streak(data['dates'])}` **Days**")
        await event.client.send_file(event.chat_id, path, caption=caption)
        await event.delete()
    finally:
        if os.path.exists(path):
            os.remove(path)


@client.Command(command=r"WrappedTheme(?:\s+(\w+))?")
async def wrappedtheme(event):
    name = (event.pattern_match.group(1) or "").title()
    if name not in THEMES:
        current = event.client.DB.get_key(THEME_KEY) or "Night"
        return await event.edit(f"**֍ Current Theme:** `{current}`\n\n**֍ Themes:**\n"
                                + "\n".join(f"▪️ `{client.CMD}WrappedTheme {key}`" for key in THEMES))
    event.client.DB.set_key(THEME_KEY, name)
    await event.edit(f"**֍ The Wrapped Theme Is Set To** `{name}`")
