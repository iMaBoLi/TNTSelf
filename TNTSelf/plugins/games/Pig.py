from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby, FIRST_MOVE, first_player
import random
import secrets
import time
from TNTSelf.functions.strings import themed

__NAME__ = "Pig Dice"
__INFO__ = {
    "Help": "To Create Pig Dice Game And Play With Friends!",
    "Commands": {
        "{CMD}GMPig": {
            "Help": "To Play Pig Dice",
            "Note": "Before Starting The Host Sets The Goal Score, The Dice Sides And Who Goes First. Roll To Add To Your Turn Total. Rolling A 1 Loses The Turn Total. Hold To Bank It. First To The Goal Wins."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Pig Dice Game Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**֍ Pig Dice** (Goal: {})\n\n{}\n\n**֍ Turn Total:** `{}`\n**֍ Last Roll:** {}\n**{STR} Turn:** {}",
    "win": "**֍ Pig Dice Is Ended!**\n\n{}\n\n**֍ Winner:** {}",
}

STORE = Store("PIG_GAMES")
FACES = ["", "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣"]


def score(game):
    p1, p2 = str(game["player1"]), str(game["player2"])
    return f"{mention(p1)} : **{game['score'][p1]}**   |   {mention(p2)} : **{game['score'][p2]}**"


def keyboard(game_id):
    return [[Button.inline("🎲 Roll", f"PigRoll:{game_id}"), Button.inline("🏦 Hold", f"PigHold:{game_id}")]]


def render(game):
    last = (FACES[game["last"]] if int(game["settings"]["sides"]) == 6 else f"`{game['last']}`") if game["last"] else "—"
    return client.getstrings(STRINGS)["board"].format(game["settings"]["goal"], score(game), game["turn_total"], last, mention(game["turn"]))


def other(game, user_id):
    return game["player2"] if user_id == game["player1"] else game["player1"]


@client.Command(command="GMPig")
async def piggame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "PigGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="PigGAME")
async def inlinepig(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"score": {}, "turn": None, "turn_total": 0, "last": 0})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Pig Dice 🐷")])


async def startpig(event, games, game_id, game):
    game["score"] = {str(game["player1"]): 0, str(game["player2"]): 0}
    game["turn"] = first_player(game)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id))


LOBBY = Lobby("Pig", "Pig Dice", "🐷", [
    ("goal", "Goal Score", [50, 20, 30, 75, 100, 150]),
    ("sides", "Dice Sides", [6, 4, 8, 10, 12, 20]),
    FIRST_MOVE,
], STORE.load, STORE.save, startpig)


def check(event, game):
    strings = client.getstrings(STRINGS)
    if not game:
        return strings["notgame"], True
    if event.sender_id not in (game["player1"], game["player2"]):
        return strings["notplayer"], False
    if event.sender_id != game["turn"]:
        return strings["notturn"], False
    return None, False


@client.Callback(data=r"PigRoll\:(.*)", onlysubs=False)
async def rollpig(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = STORE.load()
    game = games.get(game_id)
    error, ended = check(event, game)
    if error:
        return await (event.edit(themed(error)) if ended else event.answer(error, alert=True))
    roll = random.randint(1, int(game["settings"]["sides"]))
    game["last"] = roll
    if roll == 1:
        game["turn_total"] = 0
        game["turn"] = other(game, event.sender_id)
        await event.answer("🐷 Rolled 1! Turn Lost.")
    else:
        game["turn_total"] += roll
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id))


@client.Callback(data=r"PigHold\:(.*)", onlysubs=False)
async def holdpig(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = STORE.load()
    game = games.get(game_id)
    error, ended = check(event, game)
    if error:
        return await (event.edit(themed(error)) if ended else event.answer(error, alert=True))
    if game["turn_total"] == 0:
        return await event.answer("🚫 Roll First!", alert=True)
    key = str(event.sender_id)
    game["score"][key] += game["turn_total"]
    game["turn_total"] = 0
    game["last"] = 0
    if game["score"][key] >= int(game["settings"]["goal"]):
        games.pop(game_id, None)
        STORE.save(games)
        return await event.edit(text=client.getstrings(STRINGS)["win"].format(score(game), mention(event.sender_id))
                                + economy.duel(game, event.sender_id, "Pig Dice"))
    game["turn"] = other(game, event.sender_id)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id))
