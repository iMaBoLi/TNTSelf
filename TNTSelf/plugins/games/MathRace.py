from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention
import random
import secrets
import time

__NAME__ = "Math Race"
__INFO__ = {
    "Help": "To Create Math Race Game And Play With Friends!",
    "Commands": {
        "{CMD}GMMath": {
            "Help": "To Play Math Race",
            "Note": "Both players see the same question; the first correct answer scores. First to 5 points wins, a wrong answer locks you out of that question."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Math Race Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "locked": "🔒 You Already Answered Wrong This Round!",
    "round": "**🧮 Math Race - Round {}**\n\n{}\n\n**❓ `{}` = ?**\n\n{}",
    "win": "**🧮 Math Race Is Ended!**\n\n{}\n\n**🎉 Winner:** {}",
}

STORE = Store("MATH_GAMES", 3600)
TARGET = 5


def question():
    op = random.choice("+-*")
    if op == "*":
        a, b = random.randint(2, 12), random.randint(2, 12)
        answer = a * b
    elif op == "+":
        a, b = random.randint(10, 99), random.randint(10, 99)
        answer = a + b
    else:
        a, b = random.randint(20, 99), random.randint(1, 19)
        answer = a - b
    options = {answer}
    while len(options) < 4:
        options.add(max(0, answer + random.choice([-1, 1]) * random.randint(1, 12)))
    options = sorted(options)
    random.shuffle(options)
    return f"{a} {op.replace('*', '×')} {b}", answer, options


def new_round(game):
    text, answer, options = question()
    game.update({"q": text, "answer": answer, "options": options, "locked": []})
    game["round"] = game.get("round", 0) + 1


def score(game):
    p1, p2 = str(game["player1"]), str(game["player2"])
    return f"{mention(p1)} : **{game['score'][p1]}**\n{mention(p2)} : **{game['score'][p2]}**"


def render(game):
    return client.getstrings(STRINGS)["round"].format(game["round"], score(game), game["q"],
                                                      f"**{client.STR} First To {TARGET} Wins!**")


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
    games[game_id] = {"player1": event.sender_id, "player2": None, "score": {}, "created": time.time()}
    STORE.save(games)
    buttons = [[Button.inline("• Join Game •", f"MathJoin:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Math Race 🧮",
                                              text=client.getstrings(STRINGS)["creategame"], buttons=buttons)])


@client.Callback(data=r"MathJoin\:(.*)", onlysubs=False)
async def joinmath(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = STORE.load()
    game = games.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    if game["player2"] is not None:
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    if event.sender_id == game["player1"]:
        return await event.answer(client.getstrings(STRINGS)["playself"], alert=True)
    game["player2"] = event.sender_id
    game["score"] = {str(game["player1"]): 0, str(game["player2"]): 0}
    new_round(game)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))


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
    if game["score"][pid] >= TARGET:
        games.pop(game_id, None)
        STORE.save(games)
        return await event.edit(text=strings["win"].format(score(game), mention(pid)))
    new_round(game)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))
