"""Esm Famil: group game with timed rounds, voting and leaderboard.

Players join from the inline lobby and send their answers to the manager bot in
private with /esm, so nobody can copy from the group.
"""
import asyncio
import random
import secrets
import time

from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button, markup
from TNTSelf.functions.strings import themed

__NAME__ = "Esm Famil"
__INFO__ = {
    "Help": "To Play Esm Famil With Your Friends In Groups!",
    "Commands": {
        "{CMD}GMEsm": {
            "Help": "To Create A Game",
            "Note": "2 To 10 Players. Answers Are Sent To The Bot In Private With /esm. Voting Rejects Wrong Answers."
        },
        "{CMD}EsmTop": {"Help": "To See The Leaderboard"}
    }
}
client.HELP.update({__NAME__: __INFO__})

PRESETS = {
    "Classic": ["Name", "Family", "City", "Country", "Food", "Animal", "Object"],
    "Quick": ["Name", "City", "Animal", "Food", "Object"],
    "Full": ["Name", "Family", "City", "Country", "Food", "Animal", "Object", "Fruit", "Color", "Job", "Flower"],
    "Fun": ["Name", "Actor", "Movie", "Singer", "Brand", "Car", "Sport"],
}
LETTERS = "ابپتجچحخدرزسشعفقکگلمنوهی"
SETTINGS = [
    ("rounds", "Rounds", [3, 5, 8, 1]),
    ("seconds", "Time (Seconds)", [120, 180, 60, 90]),
    ("preset", "Categories", list(PRESETS)),
    ("stop", "Stop Button", ["On", "Off"]),
]
MAX_PLAYERS = 10
STATS_KEY = "ESM_STATS"
GAMES = {}


def normalize(word):
    word = str(word).replace("ي", "ی").replace("ك", "ک").replace("\u200c", "").replace(" ", "")
    return word.replace("آ", "ا")


def clean(word, limit=20):
    for char in "*_`[]|~":
        word = word.replace(char, "")
    return " ".join(word.split())[:limit]


def name_of(game, uid):
    return f"[{game['players'][uid]}](tg://user?id={uid})"


def button(game, label, action, arg=0, arg2=0):
    return Button.inline(label, data=f"Esm:{game['id']}:{action}:{arg}:{arg2}")


def categories(game):
    return PRESETS[game["settings"]["preset"]]


# ------------------------------------------------------------------ views
def lobby_view(game):
    lines = ["**֍ Esm Famil Game**", "", f"**֍ Host:** {name_of(game, game['host'])}",
             f"👥 Players ({len(game['players'])}/{MAX_PLAYERS}):"]
    lines += [f"▪️ {name_of(game, uid)}" for uid in game["players"]]
    lines += ["", "📚 " + ", ".join(categories(game)), "",
              "Answers Are Sent To The Bot In Private In Persian. Every Player Must Have Started The Bot."]
    options = [button(game, f"{label}: {game['settings'][key]}", "opt", i)
               for i, (key, label, _) in enumerate(SETTINGS)]
    rows = [options[:2], options[2:],
            [button(game, "✋ Join / Leave", "join"), button(game, "▶️ Start", "start")],
            [button(game, "🏆 Ranking", "top"), button(game, "❌ Cancel", "cancel")]]
    return "\n".join(lines), rows


def play_view(game):
    left = max(0, int(game["ends"] - time.time()))
    lines = [f"**֍ Round {game['round']} Of {game['settings']['rounds']}**", "",
             f"**֍ Letter:** **《 {game['letter']} 》**", f"**֍ Time Left At The Last Update:** `{left}` Seconds",
             "📚 " + ", ".join(categories(game)), ""]
    for uid in game["players"]:
        count = sum(1 for v in game["answers"].get(uid, {}).values() if v)
        lines.append(f"{'✅' if count else '⏳'} {name_of(game, uid)} - {count}/{len(categories(game))}")
    lines += ["", f"📩 In Private Of @{client.bot.me.username} Send: `/esm` And Then One Answer Per Line"]
    if game["stopped"]:
        lines.append("\n**֍ Stop! A Few Seconds Until The Round Ends**")
    rows = [[button(game, "📖 My Guide", "help")]]
    if game["settings"]["stop"] == "On":
        rows[0].append(button(game, "🛑 Stop", "stop"))
    rows.append([button(game, "⏹ End Round", "end"), button(game, "❌ Cancel Game", "cancel")])
    return "\n".join(lines), rows


def valid(game, uid, category):
    word = normalize(game["answers"].get(uid, {}).get(category, ""))
    if len(word) < 2 or not word.startswith(normalize(game["letter"])):
        return ""
    votes = game["votes"].get((uid, category), set())
    # Rejected when at least half of the other players vote against it.
    if votes and len(votes) * 2 >= len(game["players"]) - 1:
        return ""
    return word


def round_points(game):
    points = {uid: {} for uid in game["players"]}
    for category in categories(game):
        words = {uid: valid(game, uid, category) for uid in game["players"]}
        filled = [w for w in words.values() if w]
        for uid, word in words.items():
            if not word:
                points[uid][category] = 0
            elif len(filled) == 1:
                points[uid][category] = 15
            else:
                points[uid][category] = 10 if filled.count(word) == 1 else 5
    return points


def review_view(game):
    points = round_points(game)
    last = game["round"] >= int(game["settings"]["rounds"])
    lines = [f"**֍ Results Of Round {game['round']} · Letter {game['letter']}**"]
    for category in categories(game):
        lines.append(f"\n**֍ {category}:**")
        for uid in game["players"]:
            word = game["answers"].get(uid, {}).get(category) or "-"
            mark = "🚫 " if game["votes"].get((uid, category)) else ""
            lines.append(f"▫️ {game['players'][uid]}: {mark}{word} `{points[uid][category]}`")
    lines.append("\n**֍ Points Of This Round:**")
    lines += [f"{name_of(game, uid)}: `{sum(points[uid].values())}` (Previous Total `{game['scores'][uid]}`)"
              for uid in game["players"]]
    lines.append("\nTap A Category To Reject A Wrong Answer. Votes Of Half Of The Other Players Are Enough.")
    buttons = [button(game, f"⚖️ {name}", "judge", i) for i, name in enumerate(categories(game))]
    rows = [buttons[i:i + 3] for i in range(0, len(buttons), 3)]
    rows.append([button(game, "🏁 Final Result" if last else "▶️ Next Round", "next")])
    return "\n".join(lines)[:4096], rows


def judge_view(game, index):
    category = categories(game)[index]
    rows = []
    for number, uid in enumerate(game["players"]):
        word = game["answers"].get(uid, {}).get(category)
        if word:
            votes = len(game["votes"].get((uid, category), ()))
            rows.append([button(game, f"🚫 {word} - {game['players'][uid]} ({votes})", "vote", index, number)])
    rows.append([button(game, "🔙 Back", "back")])
    return f"**֍ Judging {category} · Letter {game['letter']}**\n\nTap The Wrong Answer. Tap Again To Remove Your Vote.", rows


# ------------------------------------------------------------------ flow
async def show(game, view):
    """Edit the group message from outside a callback (timer and private answers)."""
    text, rows = view
    try:
        await client.bot.edit_inline_text(game["message"], text, reply_markup=markup(rows))
    except Exception:
        client.LOGS.debug("Esm Famil message edit failed", exc_info=True)


async def finish_round(game, number):
    if game["phase"] != "play" or game["round"] != number:
        return
    game["phase"] = "review"
    await show(game, review_view(game))


async def timer(game, number):
    while game["phase"] == "play" and game["round"] == number and GAMES.get(game["id"]) is game:
        if time.time() >= game["ends"]:
            return await finish_round(game, number)
        await asyncio.sleep(1)


async def start_round(game):
    game["round"] += 1
    pool = [c for c in LETTERS if c not in game["used"]] or list(LETTERS)
    game["letter"] = random.choice(pool)
    game["used"].append(game["letter"])
    game.update(phase="play", answers={}, votes={}, stopped=False,
                ends=time.time() + int(game["settings"]["seconds"]))
    game["task"] = asyncio.create_task(timer(game, game["round"]))
    template = "\n".join(f"{c}: " for c in categories(game))
    for uid in game["players"]:
        try:
            await client.bot.send_message(
                uid, f"**֍ Round {game['round']} · Letter 《 {game['letter']} 》\n"
                     f"Copy This Text, Fill It And Send It:**\n\n`/esm\n{template}`")
        except Exception:
            client.LOGS.debug("Could not message an Esm Famil player", exc_info=True)


def final_text(game):
    ranking = sorted(game["players"], key=lambda u: -game["scores"][u])
    medals = ["🥇", "🥈", "🥉"]
    lines = ["**֍ Esm Famil Is Over**", ""]
    lines += [f"{medals[i] if i < 3 else '▪️'} {name_of(game, uid)}: `{game['scores'][uid]}`"
              for i, uid in enumerate(ranking)]
    stats = client.DB.get_key(STATS_KEY) or {}
    best = game["scores"][ranking[0]]
    for uid in game["players"]:
        row = stats.get(str(uid)) or {"games": 0, "wins": 0, "points": 0}
        row["name"] = game["players"][uid]
        row["games"] += 1
        row["wins"] += int(best > 0 and game["scores"][uid] == best)
        row["points"] += game["scores"][uid]
        stats[str(uid)] = row
    client.DB.set_key(STATS_KEY, stats)
    won = [u for u in game["players"] if best > 0 and game["scores"][u] == best]
    coins = economy.result("Esm Famil", won, [u for u in game["players"] if u not in won]) if len(game["players"]) > 1 else ""
    return "\n".join(lines) + coins


def top_text():
    stats = client.DB.get_key(STATS_KEY) or {}
    if not stats:
        return "No Game Has Been Recorded Yet."
    rows = sorted(stats.values(), key=lambda r: (-r["wins"], -r["points"]))[:10]
    return "🏆 Top Players\n" + "\n".join(
        f"{i}. {r['name'][:12]}: {r['wins']} Wins, {r['points']} Points" for i, r in enumerate(rows, 1))


# ------------------------------------------------------------------ handlers
@client.Command(command="GMEsm")
async def esmgame(event):
    await event.edit(client.STRINGS["wait"])
    result = await event.client.inline_query(client.bot.me.username, "EsmGAME")
    await result[0].click(event.chat_id)
    await event.delete()


@client.Command(command="EsmTop")
async def esmtop(event):
    await event.edit(themed(top_text()))


@client.Inline(pattern="^EsmGAME$")
async def inlineesm(event):
    for gid, old in list(GAMES.items()):
        if time.time() - old["created"] > 6 * 3600:
            GAMES.pop(gid)
    gid = secrets.token_hex(4)
    first = clean(getattr(event.from_user, "first_name", None) or str(event.sender_id))
    game = {"id": gid, "host": event.sender_id, "players": {event.sender_id: first or "Host"},
            "settings": {key: values[0] for key, _, values in SETTINGS}, "phase": "lobby",
            "round": 0, "used": [], "scores": {}, "created": time.time()}
    GAMES[gid] = game
    text, rows = lobby_view(game)
    await event.answer([event.builder.article("TNTSelf - Esm Famil 🎲", text=text, buttons=rows)], cache_time=0)


@client.Callback(data=r"^Esm:([0-9a-f]+):([a-z]+):(\d+):(\d+)$", onlysubs=False)
async def esmcallback(event):
    gid = event.data_match.group(1).decode("utf-8")
    action = event.data_match.group(2).decode("utf-8")
    arg, arg2 = int(event.data_match.group(3)), int(event.data_match.group(4))
    game, uid = GAMES.get(gid), event.sender_id
    if not game:
        return await event.edit("**֍ This Game Is Over Or Was Not Found. Create A New One.**")
    if event.inline_message_id:
        game["message"] = event.inline_message_id
    phase, host = game["phase"], uid == game["host"]

    if action == "top":
        return await event.answer(top_text()[:200], alert=True)
    if action == "cancel":
        if not host:
            return await event.answer("Only The Host Can Cancel.", alert=True)
        GAMES.pop(gid, None)
        return await event.edit("**֍ The Game Was Cancelled By The Host.**")

    if phase == "lobby":
        if action == "join":
            if host:
                return await event.answer("The Host Is Always In The Game.", alert=True)
            if uid in game["players"]:
                game["players"].pop(uid)
            elif len(game["players"]) >= MAX_PLAYERS:
                return await event.answer("The Game Is Full.", alert=True)
            else:
                game["players"][uid] = clean(getattr(event.from_user, "first_name", None) or str(uid)) or str(uid)
        elif action == "opt":
            if not host:
                return await event.answer("Only The Host Can Change Settings.", alert=True)
            key, _, values = SETTINGS[arg]
            game["settings"][key] = values[(values.index(game["settings"][key]) + 1) % len(values)]
        elif action == "start":
            if not host:
                return await event.answer("Only The Host Can Start.", alert=True)
            if len(game["players"]) < 2:
                return await event.answer("At Least 2 Players Are Needed.", alert=True)
            game["scores"] = {player: 0 for player in game["players"]}
            await start_round(game)
            return await show(game, play_view(game))
        else:
            return await event.answer()
        text, rows = lobby_view(game)
        return await event.edit(text=text, buttons=rows)

    if uid not in game["players"]:
        return await event.answer("You Are Not In This Game.", alert=True)

    if phase == "play":
        if action == "help":
            mine = game["answers"].get(uid, {})
            summary = ", ".join(f"{c}: {mine.get(c) or '-'}" for c in categories(game))
            return await event.answer(f"Letter {game['letter']}. Send /esm In Private Of The Bot.\n{summary}"[:200], alert=True)
        if action == "stop":
            mine = game["answers"].get(uid, {})
            if not all(mine.get(c) for c in categories(game)):
                return await event.answer("Fill All Categories First.", alert=True)
            if game["stopped"]:
                return await event.answer("Stop Was Already Pressed.")
            game["stopped"] = True
            game["ends"] = min(game["ends"], time.time() + 10)
            text, rows = play_view(game)
            return await event.edit(text=text, buttons=rows)
        if action == "end":
            if not host:
                return await event.answer("Only The Host Can End The Round.", alert=True)
            return await finish_round(game, game["round"])
        return await event.answer()

    if phase == "review":
        if action == "judge":
            text, rows = judge_view(game, arg)
        elif action == "back":
            text, rows = review_view(game)
        elif action == "vote":
            players = list(game["players"])
            target, category = players[arg2], categories(game)[arg]
            if target == uid:
                return await event.answer("You Cannot Vote For Your Own Answer.", alert=True)
            votes = game["votes"].setdefault((target, category), set())
            votes.symmetric_difference_update({uid})
            text, rows = judge_view(game, arg)
        elif action == "next":
            if not host:
                return await event.answer("Only The Host Can Continue.", alert=True)
            for player, scores in round_points(game).items():
                game["scores"][player] += sum(scores.values())
            if game["round"] >= int(game["settings"]["rounds"]):
                GAMES.pop(gid, None)
                return await event.edit(final_text(game))
            await start_round(game)
            return await show(game, play_view(game))
        else:
            return await event.answer()
        return await event.edit(text=text, buttons=rows)
    await event.answer()


def parse_answers(game, body):
    """Accept 'category: word' lines, or plain lines in category order ('-' for empty)."""
    names = categories(game)
    lines = [line.strip() for line in body.strip().splitlines() if line.strip()]
    answers = {}
    named = any(":" in line for line in lines)
    for index, line in enumerate(lines):
        if named:
            key, _, value = line.partition(":")
            key = normalize(key)
            category = next((n for n in names if normalize(n) == key), None)
        else:
            category, value = (names[index] if index < len(names) else None), line
        value = clean(value)
        if category:
            answers[category] = "" if value == "-" else value
    return answers


@client.BotCommand(pattern=r"/esm(?:@\w+)?(?:\s+([\s\S]+))?")
async def esmanswer(event):
    uid = event.sender_id
    active = [g for g in GAMES.values() if g["phase"] == "play" and uid in g["players"]]
    if not active:
        return await event.reply("**֍ You Have No Active Round Right Now.**")
    game = max(active, key=lambda g: g["created"])
    body = (event.text or "").split(maxsplit=1)
    answers = parse_answers(game, body[1]) if len(body) > 1 else {}
    if not answers:
        return await event.reply(f"**֍ Letter 《 {game['letter']} 》. Write One Answer Per Line After /esm.**")
    game["answers"].setdefault(uid, {}).update(answers)
    mine = game["answers"][uid]
    letter = normalize(game["letter"])
    summary = "\n".join(
        f"{'✅' if normalize(mine.get(c, '')).startswith(letter) else '❌'} {c}: {mine.get(c) or '-'}"
        for c in categories(game))
    await event.reply(f"**֍ Your Answers Were Saved. You Can Send Again Until The Round Ends.**\n\n{summary}")
    if game.get("message"):
        await show(game, play_view(game))
