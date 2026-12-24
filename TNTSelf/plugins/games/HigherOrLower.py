from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby, FIRST_MOVE, first_player
import random
import secrets

__NAME__ = "Higher Or Lower"
__INFO__ = {
    "Help": "To Create Higher Or Lower Game And Play With Friends!",
    "Commands": {
        "{CMD}GMHigher": {
            "Help": "To Play Higher Or Lower",
            "Note": "Before Starting The Host Sets The Target Score, What A Wrong Guess Does And Who Goes First. A Card Is Shown And The Current Player Guesses Whether The Next Card Is Higher Or Lower. A Right Guess Scores A Point And The First To The Target Wins."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Higher Or Lower Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**֍ Higher Or Lower** (Target: {})\n\n{}\n\n**{STR} Card:** {}\n**{STR} Turn:** {}",
    "result": "**֍ Higher Or Lower** (Target: {})\n\n{}\n\n**{STR} Last Card:** {}\n**{STR} Guess:** {} {}  |  **New Card:** {}\n**{STR} Turn:** {}",
    "win": "**֍ Higher Or Lower Is Ended!**\n\n{}\n\n**֍ Winner:** {}",
}

STORE = Store("HIGHER_GAMES", 3600)
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
SUITS = ["♠️", "♥️", "♦️", "♣️"]


def draw():
    return random.randint(0, 12), random.choice(SUITS)


def card_text(card):
    rank, suit = card
    return f"`{RANKS[rank]}`{suit}"


def score(game):
    p1, p2 = str(game["player1"]), str(game["player2"])
    return f"{mention(p1)} : **{game['score'][p1]}**   |   {mention(p2)} : **{game['score'][p2]}**"


def keyboard(game_id):
    return [[
        Button.inline("⬆️ Higher", f"HigherGo:{game_id}:h"),
        Button.inline("⬇️ Lower", f"HigherGo:{game_id}:l"),
    ]]


def render(game, text=None):
    strings = client.getstrings(STRINGS)
    if text:
        return strings["result"].format(game["settings"]["target"], score(game), card_text(game["card"]),
                                        text["guess"], text["mark"], card_text(text["new"]), mention(game["turn"]))
    return strings["board"].format(game["settings"]["target"], score(game), card_text(game["card"]),
                                   mention(game["turn"]))


def other(game, user_id):
    return game["player2"] if user_id == game["player1"] else game["player1"]


@client.Command(command="GMHigher")
async def highergame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "HigherGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="HigherGAME")
async def inlinehigher(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"card": None, "score": {}, "turn": None})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Higher Or Lower 🃏")])


async def starthigher(event, games, game_id, game):
    game["card"] = draw()
    game["score"] = {str(game["player1"]): 0, str(game["player2"]): 0}
    game["turn"] = first_player(game)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id))


LOBBY = Lobby("Higher", "Higher Or Lower", "🃏", [
    ("target", "Target Score", [10, 5, 7, 15, 20, 30]),
    ("onwrong", "On Wrong Guess", ["Pass Turn", "Lose Point"]),
    FIRST_MOVE,
], STORE.load, STORE.save, starthigher)


@client.Callback(data=r"HigherGo\:(.*)\:(h|l)", onlysubs=False)
async def guesshigher(event):
    game_id = event.data_match.group(1).decode("utf-8")
    guess = event.data_match.group(2).decode("utf-8")
    games = STORE.load()
    game = games.get(game_id)
    strings = client.getstrings(STRINGS)
    if not game:
        return await event.edit(strings["notgame"])
    pid = str(event.sender_id)
    if pid not in game["score"]:
        return await event.answer(strings["notplayer"], alert=True)
    if event.sender_id != game["turn"]:
        return await event.answer(strings["notturn"], alert=True)
    old_rank = game["card"][0]
    new_rank, new_suit = draw()
    while new_rank == old_rank:
        new_rank, new_suit = draw()
    correct = new_rank > old_rank if guess == "h" else new_rank < old_rank
    text = {"guess": "Higher ⬆️" if guess == "h" else "Lower ⬇️",
            "new": (new_rank, new_suit), "mark": "✅" if correct else "❌"}
    game["card"] = (new_rank, new_suit)
    if correct:
        game["score"][pid] += 1
        if game["score"][pid] >= int(game["settings"]["target"]):
            games.pop(game_id, None)
            STORE.save(games)
            return await event.edit(text=strings["win"].format(score(game), mention(event.sender_id))
                                    + economy.duel(game, event.sender_id, "Higher Or Lower"))
    else:
        if game["settings"]["onwrong"] == "Lose Point":
            game["score"][pid] = max(0, game["score"][pid] - 1)
        game["turn"] = other(game, event.sender_id)
    STORE.save(games)
    await event.edit(text=render(game, text), buttons=keyboard(game_id))
