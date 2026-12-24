from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby
import random
import secrets
import time

__NAME__ = "Math Race"
__INFO__ = {
    "Help": "To Create Math Race Game And Play With Friends!",
    "Commands": {
        "{CMD}GMMath": {
            "Help": "To Play Math Race",
            "Note": "Before Starting The Host Sets The Score Target, Difficulty And Operations. A Right Answer Scores A Point; A Wrong Answer Locks You Out Of The Round. First To The Target Wins."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Math Race Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "locked": "🔒 You Already Answered Wrong This Round!",
    "round": "**֍ Math Race - Round {}**\n\n{}\n\n**֍ `{}` = ?**\n\n{}",
    "win": "**֍ Math Race Is Ended!**\n\n{}\n\n**֍ Winner:** {}",
}

STORE = Store("MATH_GAMES", 3600)
RANGES = {
    "Easy": {"mul": (2, 9), "add": (5, 49), "sub": (10, 49, 1, 9)},
    "Normal": {"mul": (2, 12), "add": (10, 99), "sub": (20, 99, 1, 19)},
    "Hard": {"mul": (6, 25), "add": (100, 999), "sub": (100, 999, 10, 99)},
}
OPS = {"All": "+-*", "Plus/Minus": "+-", "Multiply": "*", "Plus": "+", "Minus": "-"}


def question(settings):
    rng = RANGES[settings["difficulty"]]
    op = random.choice(OPS[settings["ops"]])
    if op == "*":
        a, b = random.randint(*rng["mul"]), random.randint(*rng["mul"])
        answer = a * b
    elif op == "+":
        a, b = random.randint(*rng["add"]), random.randint(*rng["add"])
        answer = a + b
    else:
        lo, hi, blo, bhi = rng["sub"]
        a, b = random.randint(lo, hi), random.randint(blo, bhi)
        answer = a - b
    spread = max(12, answer // 5)
    options = {answer}
    while len(options) < 4:
        options.add(max(0, answer + random.choice([-1, 1]) * random.randint(1, spread)))
    options = sorted(options)
    random.shuffle(options)
    return f"{a} {op.replace('*', '×')} {b}", answer, options


def new_round(game):
    text, answer, options = question(game["settings"])
    game.update({"q": text, "answer": answer, "options": options, "locked": []})
    game["round"] = game.get("round", 0) + 1


def score(game):
    p1, p2 = str(game["player1"]), str(game["player2"])
    return f"{mention(p1)} : **{game['score'][p1]}**\n{mention(p2)} : **{game['score'][p2]}**"


def render(game):
    return client.getstrings(STRINGS)["round"].format(game["round"], score(game), game["q"],
                                                      f"**{client.STR} First To {game['settings']['target']} Wins!**")


def keyboard(game_id, game):
    return [[Button.inline(str(o), f"MathAns:{game_id}:{o}") for o in game["options"]]]


@client.Command(command="GMMath")
async def mathgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "MathGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="MathGAME")
async def inlinemath(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"score": {}})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Math Race 🧮")])


async def startmath(event, games, game_id, game):
    game["score"] = {str(game["player1"]): 0, str(game["player2"]): 0}
    new_round(game)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))


LOBBY = Lobby("Math", "Math Race", "🧮", [
    ("target", "Score Target", [5, 3, 7, 10, 15]),
    ("difficulty", "Difficulty", ["Normal", "Easy", "Hard"]),
    ("ops", "Operations", list(OPS)),
], STORE.load, STORE.save, startmath)


@client.Callback(data=r"MathAns\:(.*)\:(\d+)", onlysubs=False)
async def answermath(event):
    game_id = event.data_match.group(1).decode("utf-8")
    value = int(event.data_match.group(2))
    games = STORE.load()
    game = games.get(game_id)
    strings = client.getstrings(STRINGS)
    if not game:
        return await event.edit(strings["notgame"])
    pid = str(event.sender_id)
    if pid not in game["score"]:
        return await event.answer(strings["notplayer"], alert=True)
    if pid in game["locked"]:
        return await event.answer(strings["locked"], alert=True)
    if value != game["answer"]:
        game["locked"].append(pid)
        if len(game["locked"]) >= 2:
            new_round(game)
            STORE.save(games)
            await event.answer("❌ Both Wrong! New Question.")
            return await event.edit(text=render(game), buttons=keyboard(game_id, game))
        STORE.save(games)
        return await event.answer("❌ Wrong!", alert=True)
    game["score"][pid] += 1
    if game["score"][pid] >= int(game["settings"]["target"]):
        games.pop(game_id, None)
        STORE.save(games)
        return await event.edit(text=strings["win"].format(score(game), mention(pid)) + economy.duel(game, pid, "Math Race"))
    new_round(game)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))
