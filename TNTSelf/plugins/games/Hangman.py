from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby, FIRST_MOVE, first_player
import random
import secrets
import string
import time

__NAME__ = "Hangman Duel"
__INFO__ = {
    "Help": "To Create Hangman Duel Game And Play With Friends!",
    "Commands": {
        "{CMD}GMHang": {
            "Help": "To Play Hangman Duel",
            "Note": "Before Starting The Host Sets The Allowed Wrong Guesses, Word Length, What A Wrong Guess Does To The Turn And Who Goes First. A Right Letter Scores Per Occurrence. The Game Ends When The Word Is Found Or The Wrong Guesses Run Out; The Higher Score Wins."
                    "The Game Ends When The Word Is Found Or After 7 Wrong Guesses; The Higher Score Wins."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Hangman Duel Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**֍ Hangman Duel**\n\n{}\n\n`{}`\n\n**֍ Wrong:** `{}/{}` {}\n**{STR} Turn:** {}",
    "end": "**֍ Hangman Duel Is Ended!**\n\n{}\n\nThe Word Was: `{}`\n\n{}",
}

STORE = Store("HANGMAN_GAMES")
WORDS = ["CODE", "BIRD", "MOON", "FISH", "TREE", "RAIN", "GAME", "STAR", "CLOUD", "RIVER", "HOUSE", "TIGER", "MUSIC", "PIZZA",
         "BEACH", "STORM", "PYTHON", "TELEGRAM", "RAILWAY", "KEYBOARD", "ROCKET", "PLANET", "GUITAR", "CASTLE", "DRAGON", "JUNGLE",
         "MONKEY", "PUZZLE", "WINDOW", "BRIDGE", "SILVER", "THUNDER", "CAMERA", "BOTTLE", "FOREST", "ISLAND",
         "MIRROR", "ORANGE", "PIRATE", "SUMMER", "TUNNEL", "VOLCANO", "WIZARD", "GALAXY", "HOCKEY", "LANTERN",
         "ADVENTURE", "CHOCOLATE", "ELEPHANT", "MOUNTAIN", "NOTEBOOK", "UNIVERSE", "BUTTERFLY", "KEYBOARDS"]
LENGTHS = {"Any": (1, 99), "Short": (1, 5), "Medium": (6, 7), "Long": (8, 99)}
STAGES = ["", "😐", "😕", "😟", "😨", "😰", "😱", "💀"]


def stage(wrong, maxwrong):
    return STAGES[min(len(STAGES) - 1, round(wrong * (len(STAGES) - 1) / maxwrong))]


def score(game):
    p1, p2 = str(game["player1"]), str(game["player2"])
    return f"{mention(p1)} : **{game['score'][p1]}**   |   {mention(p2)} : **{game['score'][p2]}**"


def masked(game):
    return " ".join(c if c in game["guessed"] else "_" for c in game["word"])


def keyboard(game_id, game):
    letters = [Button.inline("·" if c in game["guessed"] else c, f"HangGuess:{game_id}:{c}")
               for c in string.ascii_uppercase]
    return [letters[i:i + 7] for i in range(0, 26, 7)]


def render(game):
    wrong = len([c for c in game["guessed"] if c not in game["word"]])
    return client.getstrings(STRINGS)["board"].format(score(game), masked(game), wrong, game["settings"]["maxwrong"],
                                                     stage(wrong, int(game["settings"]["maxwrong"])), mention(game["turn"]))


@client.Command(command="GMHang")
async def hanggame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "HangGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="HangGAME")
async def inlinehang(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"word": "", "guessed": [], "score": {}, "turn": None})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Hangman Duel 🔤")])


async def starthang(event, games, game_id, game):
    low, high = LENGTHS[game["settings"]["length"]]
    pool = [w for w in WORDS if low <= len(w) <= high] or WORDS
    game["word"] = random.choice(pool)
    game["score"] = {str(game["player1"]): 0, str(game["player2"]): 0}
    game["turn"] = first_player(game)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))


LOBBY = Lobby("Hang", "Hangman Duel", "🔤", [
    ("maxwrong", "Max Wrong Guesses", [7, 4, 5, 6, 8, 10]),
    ("length", "Word Length", list(LENGTHS)),
    ("onwrong", "On Wrong Guess", ["Pass Turn", "Keep Turn"]),
    FIRST_MOVE,
], STORE.load, STORE.save, starthang)


@client.Callback(data=r"HangGuess\:(.*)\:([A-Z])", onlysubs=False)
async def guesshang(event):
    game_id = event.data_match.group(1).decode("utf-8")
    letter = event.data_match.group(2).decode("utf-8")
    games = STORE.load()
    game = games.get(game_id)
    strings = client.getstrings(STRINGS)
    if not game:
        return await event.edit(strings["notgame"])
    if event.sender_id not in (game["player1"], game["player2"]):
        return await event.answer(strings["notplayer"], alert=True)
    if event.sender_id != game["turn"]:
        return await event.answer(strings["notturn"], alert=True)
    if letter in game["guessed"]:
        return await event.answer("🚫", alert=False)
    game["guessed"].append(letter)
    hits = game["word"].count(letter)
    if hits:
        game["score"][str(event.sender_id)] += hits
    elif game["settings"]["onwrong"] == "Pass Turn":
        game["turn"] = game["player2"] if event.sender_id == game["player1"] else game["player1"]
    wrong = len([c for c in game["guessed"] if c not in game["word"]])
    found = all(c in game["guessed"] for c in game["word"])
    if found or wrong >= int(game["settings"]["maxwrong"]):
        games.pop(game_id, None)
        STORE.save(games)
        s1, s2 = game["score"][str(game["player1"])], game["score"][str(game["player2"])]
        result = "**֍ It's A Draw!**" if s1 == s2 else f"**֍ Winner:** {mention(game['player1'] if s1 > s2 else game['player2'])}"
        if s1 == s2:
            coins = economy.draw(game, "Hangman")
        else:
            coins = economy.duel(game, game["player1" if s1 > s2 else "player2"], "Hangman")
        return await event.edit(text=strings["end"].format(score(game), game["word"], result) + coins)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))
