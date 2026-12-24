"""Word Guess: a Persian Wordle played entirely with inline buttons."""
import random
import secrets
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.strings import themed

__NAME__ = "Word Guess"
__INFO__ = {
    "Help": "To Play The Persian Word Guessing Game!",
    "Commands": {
        "{CMD}GMWord": {
            "Help": "To Create A Game",
            "Note": "Modes: Solo, Group, Duel And Daily. 🟩 Right Place, 🟨 Wrong Place, ➖ Not In Word."
        },
        "{CMD}WordTop": {"Help": "To See The Leaderboard"}
    }
}
client.HELP.update({__NAME__: __INFO__})

BANK = {
    "Animals": """پلنگ گراز شغال روباه خرگوش سنجاب آهو گوزن شتر گربه فیل ببر خرس گرگ کلاغ عقاب طوطی قناری بلبل اردک
               خروس ماهی کوسه نهنگ دلفین زنبور ملخ مورچه عقرب افعی تمساح کبوتر گنجشک پنگوئن زرافه میمون گاومیش
               جغد لکلک شاهین کرکس قورباغه لاکپشت مارمولک پروانه سوسمار گوسفند یوزپلنگ خرچنگ طاووس گورخر کرگدن مرغابی""",
    "Food": """کباب آبگوشت کوکو دلمه حلیم سمنو پلاو سالاد پنیر خامه کره عسل مربا انار انگور هلو گلابی خرما پسته
                بادام گردو فندق لیمو کیوی موز آلبالو گیلاس زردآلو توت انجیر خیار پیاز کاهو کلم هویج چغندر شلغم
                برنج عدس لوبیا نخود شیرینی کلوچه بستنی شربت دوغ قهوه پرتقال نارنگی هندوانه بادمجان فسنجان زعفران دارچین اسفناج""",
    "Nature": """دریا ساحل جنگل کویر صحرا دشت کوهها آبشار چشمه رودخانه مرداب تالاب جزیره آسمان ستاره خورشید مهتاب
               سیاره کهکشان باران تگرگ طوفان نسیم شبنم غروب طلوع بهار پاییز زمستان تابستان شکوفه درخت چمنزار آتشفشان گلستان کوهستان اقیانوس سنگلاخ نیزار""",
    "Objects": """کتاب دفتر مداد خودکار میز صندلی کمد تخت فرش گلیم پرده پنجره دیوار کلید قفل چراغ لامپ ساعت عینک کیف
              کفش کلاه لباس شلوار جوراب دستکش چتر آینه شانه حوله صابون قاشق چنگال چاقو بشقاب لیوان کاسه قابلمه
              سماور قوری یخچال تلفن دوربین رایانه چکش تبر قیچی سوزن تلویزیون گوشواره انگشتر دستمال پیراهن ماهیتابه""",
    "Cities And Countries": """تهران مشهد تبریز شیراز اصفهان اهواز کرمان یزد قزوین همدان اراک رشت ساری گرگان زنجان سنندج ارومیه
                    اردبیل بوشهر کاشان آبادان ایران عراق ترکیه آلمان فرانسه ژاپن مصر یونان اسپانیا برزیل کانادا هند
                    قطر عمان روسیه سوئیس اتریش کرمانشاه خرمشهر دزفول انگلیس پاکستان تایلند ارمنستان""",
}
ALPHABET = "ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی"
SETTINGS = [
    ("mode", "Mode", ["Solo", "Group", "Duel", "Daily"]),
    ("length", "Letters", [5, 4, 6]),
    ("tries", "Guesses", [6, 8, 10]),
    ("topic", "Topic", ["All", *BANK]),
    ("hints", "Hints", [2, 1, 0, 3]),
]
STATS_KEY = "WORD_STATS"
GAMES = {}


def normalize(word):
    return word.replace("آ", "ا")


def words_for(length, topic):
    source = BANK.values() if topic == "All" else [BANK[topic]]
    return sorted({normalize(w) for text in source for w in text.split()
                   if len(w) == length and set(normalize(w)) <= set(ALPHABET)})


def pick_word(settings):
    length, topic = int(settings["length"]), settings["topic"]
    if settings["mode"] == "Daily":
        # Everyone gets the same word of the day for a given length.
        day = datetime.now(ZoneInfo("Asia/Tehran")).date().isoformat()
        return random.Random(f"{day}-{length}").choice(words_for(length, "All"))
    pool = words_for(length, topic) or words_for(length, "All")
    return random.choice(pool)


def marks(guess, secret):
    result = ["➖"] * len(guess)
    remaining = []
    for i, (g, s) in enumerate(zip(guess, secret)):
        if g == s:
            result[i] = "🟩"
        else:
            remaining.append(s)
    for i, g in enumerate(guess):
        if result[i] != "🟩" and g in remaining:
            result[i] = "🟨"
            remaining.remove(g)
    return result


def button(game, label, action, arg=0):
    return Button.inline(label, data=f"Wrd:{game['id']}:{action}:{arg}")


def person(game, uid):
    return f"[{game['names'].get(uid, uid)}](tg://user?id={uid})"


def remember(game, user, uid):
    name = getattr(user, "first_name", None) or str(uid)
    game["names"][uid] = "".join(c for c in name if c not in "*_`[]|~")[:20] or str(uid)


def lobby_view(game):
    lines = ["**֍ Word Guess Game**", "", f"**֍ Host:** {person(game, game['host'])}"]
    if game["settings"]["mode"] == "Duel":
        lines.append(f"**֍ Opponent:** {person(game, game['guest']) if game['guest'] else '⏳ Waiting'}")
    lines += ["", "Solo: Host Only · Group: Everyone · Duel: Two Players In Turns · Daily: The Shared Word Of Today"]
    options = [button(game, f"{label}: {game['settings'][key]}", "opt", i)
               for i, (key, label, _) in enumerate(SETTINGS)]
    rows = [options[i:i + 2] for i in range(0, len(options), 2)]
    if game["settings"]["mode"] == "Duel" and not game["guest"]:
        rows.append([button(game, "✋ Join As Opponent", "join")])
    rows.append([button(game, "▶️ Start", "start"), button(game, "🏆 Ranking", "top"), button(game, "❌ Cancel", "cancel")])
    return "\n".join(lines), rows


def board_rows(game):
    """Guess rows and keyboard. Rows are reversed so Persian reads right to left."""
    length = int(game["settings"]["length"])
    rows = []
    known = {}
    rank = {"➖": 0, "🟨": 1, "🟩": 2}
    for guess, _ in game["guesses"]:
        result = marks(guess, game["word"])
        for letter, mark in zip(guess, result):
            if rank[mark] >= rank.get(known.get(letter), -1):
                known[letter] = mark
        rows.append([Button.inline(f"{m} {c}", data="Empty") for c, m in zip(guess, result)][::-1])
    if not game["over"]:
        current = [game["current"][i] if i < len(game["current"]) else game["revealed"].get(i, "▫️")
                   for i in range(length)]
        rows.append([Button.inline(c, data="Empty") for c in current][::-1])
        for start in range(0, len(ALPHABET), 8):
            row = []
            for index in range(start, start + 8):
                letter = ALPHABET[index]
                mark = known.get(letter)
                label = "➖" if mark == "➖" else (mark or "") + letter
                row.append(button(game, label, "key", index))
            rows.append(row[::-1])
        rows.append([button(game, "✅ Submit", "enter"), button(game, "⌫ Erase", "del")])
        hints = int(game["settings"]["hints"]) - game["used_hints"]
        rows.append([button(game, f"💡 Hint ({hints})", "hint"), button(game, "🏳 Give Up", "giveup")])
    else:
        rows.append([button(game, "🔁 Again", "again"), button(game, "🏆 Ranking", "top")])
    return rows


def board_text(game, note=""):
    settings = game["settings"]
    lines = [f"**֍ Word Guess · {settings['mode']}**",
             f"Length: `{settings['length']}` · Guesses: `{len(game['guesses'])}/{settings['tries']}`"]
    if settings["mode"] != "Daily":
        lines.append(f"Topic: `{settings['topic']}`")
    if settings["mode"] == "Duel" and not game["over"]:
        lines.append(f"Turn: {person(game, game['turn'])}")
    if game["guesses"]:
        lines.append(f"Last Guess: {person(game, game['guesses'][-1][1])}")
    lines.append("🟩 Right Place · 🟨 Wrong Place · ➖ Not In The Word")
    if note:
        lines += ["", note]
    return "\n".join(lines)


def update_stats(uid, name, won, points, used=0):
    stats = client.DB.get_key(STATS_KEY) or {}
    row = stats.get(str(uid)) or {"played": 0, "wins": 0, "points": 0, "streak": 0, "best": 0, "dist": {}}
    row["name"] = name
    row["played"] += 1
    row["points"] += points
    if won:
        row["wins"] += 1
        row["streak"] += 1
        row["best"] = max(row["best"], row["streak"])
        row["dist"][str(used)] = row["dist"].get(str(used), 0) + 1
    else:
        row["streak"] = 0
    stats[str(uid)] = row
    client.DB.set_key(STATS_KEY, stats)
    return row


def top_text():
    stats = client.DB.get_key(STATS_KEY) or {}
    if not stats:
        return "No Game Has Been Recorded Yet."
    rows = sorted(stats.values(), key=lambda r: (-r["points"], -r["wins"]))[:10]
    return "🏆 Top Players\n" + "\n".join(
        f"{i}. {r['name'][:10]}: {r['points']}⭐ {r['wins']}/{r['played']}" for i, r in enumerate(rows, 1))


def finish(game, uid, won):
    """End the game, record statistics and return the closing note."""
    game["over"] = True
    used = len(game["guesses"])
    answer = f"Word: **{game['word']}**"
    points = 0
    if won:
        points = max(5, (int(game["settings"]["tries"]) - used + 1) * 10 - game["used_hints"] * 5)
    players = [game["host"], game["guest"]] if game["settings"]["mode"] == "Duel" else list(game["guessers"] or {uid})
    daily = game["settings"]["mode"] == "Daily"
    if daily:
        done = client.DB.get_key("WORD_DAILY") or {}
        today = datetime.now(ZoneInfo("Asia/Tehran")).date().isoformat()
        key = f"{uid}-{game['settings']['length']}"
        if done.get(key) == today:
            return f"{'🎉 Correct' if won else '😔 Not This Time'}. {answer}\nThe Points Of The Word Of Today Count Only The First Time."
        done = {k: v for k, v in done.items() if v == today}
        done[key] = today
        client.DB.set_key("WORD_DAILY", done)
    streak = 0
    for player in players:
        winner = won and (game["settings"]["mode"] != "Duel" or player == uid)
        row = update_stats(player, game["names"].get(player, str(player)), winner, points if winner else 0, used)
        if player == uid:
            streak = row["streak"]
    winners = [uid] if won and game["settings"]["mode"] == "Duel" else list(players) if won else []
    coins = economy.result("Word Guess", winners, [p for p in players if p not in winners])
    if not won:
        return f"😔 Game Over. {answer}{coins}"
    note = f"🎉 {person(game, uid)} Found The Word! {answer}\n**֍ Points:** `{points}` · 🔥 Win Streak: `{streak}`"
    if daily:
        squares = "\n".join("".join(marks(g, game["word"])[::-1]) for g, _ in game["guesses"])
        note += f"\n\n{squares}"
    return note + coins


def begin(game):
    game.update(word=pick_word(game["settings"]), guesses=[], current="", revealed={}, used_hints=0,
                over=False, started=True, guessers=set())
    if game["settings"]["mode"] == "Duel":
        game["turn"] = random.choice([game["host"], game["guest"]])


@client.Command(command="GMWord")
async def wordgame(event):
    await event.edit(client.STRINGS["wait"])
    result = await event.client.inline_query(client.bot.me.username, "WordGAME")
    await result[0].click(event.chat_id)
    await event.delete()


@client.Command(command="WordTop")
async def wordtop(event):
    await event.edit(themed(top_text()))


@client.Inline(pattern="^WordGAME$")
async def inlineword(event):
    for gid, old in list(GAMES.items()):
        if time.time() - old["created"] > 24 * 3600:
            GAMES.pop(gid)
    gid = secrets.token_hex(4)
    game = {"id": gid, "host": event.sender_id, "guest": None, "names": {}, "started": False,
            "settings": {key: values[0] for key, _, values in SETTINGS}, "created": time.time()}
    remember(game, event.from_user, event.sender_id)
    GAMES[gid] = game
    text, rows = lobby_view(game)
    await event.answer([event.builder.article("TNTSelf - Word Guess 🔤", text=text, buttons=rows)], cache_time=0)


@client.Callback(data=r"^Wrd:([0-9a-f]+):([a-z]+):(\d+)$", onlysubs=False)
async def wordcallback(event):
    gid = event.data_match.group(1).decode("utf-8")
    action = event.data_match.group(2).decode("utf-8")
    arg = int(event.data_match.group(3))
    game, uid = GAMES.get(gid), event.sender_id
    if not game:
        return await event.edit("**֍ This Game Is Over Or Was Not Found. Create A New One.**")
    if action == "top":
        return await event.answer(top_text()[:200], alert=True)
    host = uid == game["host"]

    if not game["started"]:
        if action == "cancel" and host:
            GAMES.pop(gid, None)
            return await event.edit("**֍ The Game Was Cancelled.**")
        if action == "join":
            if host or game["guest"]:
                return await event.answer("There Is No Free Opponent Seat.", alert=True)
            game["guest"] = uid
            remember(game, event.from_user, uid)
        elif action == "opt" and host:
            key, _, values = SETTINGS[arg]
            game["settings"][key] = values[(values.index(game["settings"][key]) + 1) % len(values)]
        elif action == "start" and host:
            if game["settings"]["mode"] == "Duel" and not game["guest"]:
                return await event.answer("An Opponent Must Join The Duel.", alert=True)
            begin(game)
            return await event.edit(text=board_text(game), buttons=board_rows(game))
        else:
            return await event.answer("Only The Host Can Do This.", alert=True)
        text, rows = lobby_view(game)
        return await event.edit(text=text, buttons=rows)

    mode = game["settings"]["mode"]
    if mode in ("Solo", "Daily") and not host:
        return await event.answer("This Is A Solo Game. Create Your Own With GMWord.", alert=True)
    if mode == "Duel" and uid not in (game["host"], game["guest"]):
        return await event.answer("You Are Not In This Duel.", alert=True)
    if action == "again":
        if not host:
            return await event.answer("Only The Host Can Start Again.", alert=True)
        game["started"] = False
        text, rows = lobby_view(game)
        return await event.edit(text=text, buttons=rows)
    if game["over"]:
        return await event.answer("The Game Is Over.")
    if mode == "Duel" and uid != game["turn"]:
        return await event.answer("⏳ It Is The Turn Of Your Opponent.", alert=True)

    remember(game, event.from_user, uid)
    length = int(game["settings"]["length"])
    note = ""
    if action == "key":
        if len(game["current"]) >= length:
            return await event.answer("The Row Is Full. Submit Or Erase.")
        game["current"] += ALPHABET[arg]
    elif action == "del":
        if not game["current"]:
            return await event.answer()
        game["current"] = game["current"][:-1]
    elif action == "enter":
        guess = game["current"]
        if len(guess) < length:
            return await event.answer("The Word Is Not Complete.", alert=True)
        if any(guess == old for old, _ in game["guesses"]):
            return await event.answer("You Already Guessed This Word.", alert=True)
        game["guesses"].append((guess, uid))
        game["guessers"].add(uid)
        game["current"] = ""
        if guess == game["word"]:
            note = finish(game, uid, True)
        elif len(game["guesses"]) >= int(game["settings"]["tries"]):
            note = finish(game, uid, False)
        elif mode == "Duel":
            game["turn"] = game["guest"] if uid == game["host"] else game["host"]
    elif action == "hint":
        hidden = [i for i in range(length) if i not in game["revealed"]]
        if game["used_hints"] >= int(game["settings"]["hints"]) or not hidden:
            return await event.answer("No Hints Are Left.", alert=True)
        index = random.choice(hidden)
        game["revealed"][index] = game["word"][index]
        game["used_hints"] += 1
        note = f"💡 Letter {index + 1} Is «{game['word'][index]}»."
    elif action == "giveup":
        if mode == "Group" and not host:
            return await event.answer("In Group Mode Only The Host Can Give Up.", alert=True)
        if mode == "Duel":
            winner = game["guest"] if uid == game["host"] else game["host"]
            note = finish(game, winner, True)
        else:
            note = finish(game, uid, False)
    else:
        return await event.answer()
    await event.edit(text=board_text(game, note), buttons=board_rows(game))
