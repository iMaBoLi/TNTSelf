from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention
import random
import secrets
import time

__NAME__ = "Pig Dice"
__INFO__ = {
    "Help": "To Create Pig Dice Game And Play With Friends!",
    "Commands": {
        "{CMD}GMPig": {
            "Help": "To Play Pig Dice",
            "Note": "Roll to add to your turn total. A 1 loses the turn total. Hold to bank it. First to 50 wins."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Pig Dice Game Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**🐷 Pig Dice** (Goal: {})\n\n{}\n\n**Turn Total:** `{}`\n**Last Roll:** {}\n**{STR} Turn:** {}",
    "win": "**🐷 Pig Dice Is Ended!**\n\n{}\n\n**🎉 Winner:** {}",
}

STORE = Store("PIG_GAMES")
GOAL = 50
FACES = ["", "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣"]


def score(game):
    p1, p2 = str(game["player1"]), str(game["player2"])
    return f"{mention(p1)} : **{game['score'][p1]}**   |   {mention(p2)} : **{game['score'][p2]}**"


def keyboard(game_id):
    return [[Button.inline("🎲 Roll", f"PigRoll:{game_id}"), Button.inline("🏦 Hold", f"PigHold:{game_id}")]]


def render(game):
    last = FACES[game["last"]] if game["last"] else "—"
    return client.getstrings(STRINGS)["board"].format(GOAL, score(game), game["turn_total"], last, mention(game["turn"]))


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
    games[game_id] = {"player1": event.sender_id, "player2": None, "score": {}, "turn": event.sender_id,
                      "turn_total": 0, "last": 0, "created": time.time()}
    STORE.save(games)
    buttons = [[Button.inline("• Join Game •", f"PigJoin:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Pig Dice 🐷",
                                              text=client.getstrings(STRINGS)["creategame"], buttons=buttons)])


@client.Callback(data=r"PigJoin\:(.*)", onlysubs=False)
async def joinpig(event):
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
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id))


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
        return await (event.edit(error) if ended else event.answer(error, alert=True))
    roll = random.randint(1, 6)
    game["last"] = roll
    if roll == 1:
        game["turn_total"] = 0
        game["turn"] = other(game, event.sender_id)
        await event.answer("🐷 Rolled 1! Turn lost.")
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
        return await (event.edit(error) if ended else event.answer(error, alert=True))
    if game["turn_total"] == 0:
        return await event.answer("🚫 Roll First!", alert=True)
    key = str(event.sender_id)
    game["score"][key] += game["turn_total"]
    game["turn_total"] = 0
    game["last"] = 0
    if game["score"][key] >= GOAL:
        games.pop(game_id, None)
        STORE.save(games)
        return await event.edit(text=client.getstrings(STRINGS)["win"].format(score(game), mention(event.sender_id)))
    game["turn"] = other(game, event.sender_id)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id))
