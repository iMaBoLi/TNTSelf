from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention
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
            "Note": "Players take turns guessing letters of a hidden word. A right letter scores and keeps your turn. "
                    "The game ends when the word is found or after 7 wrong guesses; the higher score wins."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Hangman Duel Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**🔤 Hangman Duel**\n\n{}\n\n`{}`\n\n**Wrong:** `{}/{}` {}\n**{STR} Turn:** {}",
    "end": "**🔤 Hangman Duel Is Ended!**\n\n{}\n\nThe Word Was: `{}`\n\n{}",
}

STORE = Store("HANGMAN_GAMES")
MAX_WRONG = 7
WORDS = ["PYTHON", "TELEGRAM", "RAILWAY", "KEYBOARD", "ROCKET", "PLANET", "GUITAR", "CASTLE", "DRAGON", "JUNGLE",
         "MONKEY", "PUZZLE", "WINDOW", "BRIDGE", "SILVER", "THUNDER", "CAMERA", "BOTTLE", "FOREST", "ISLAND",
         "MIRROR", "ORANGE", "PIRATE", "SUMMER", "TUNNEL", "VOLCANO", "WIZARD", "GALAXY", "HOCKEY", "LANTERN"]
STAGES = ["", "😐", "😕", "😟", "😨", "😰", "😱", "💀"]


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
    return client.getstrings(STRINGS)["board"].format(score(game), masked(game), wrong, MAX_WRONG,
                                                     STAGES[wrong], mention(game["turn"]))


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
    games[game_id] = {"player1": event.sender_id, "player2": None, "word": random.choice(WORDS), "guessed": [],
                      "score": {}, "turn": event.sender_id, "created": time.time()}
    STORE.save(games)
    buttons = [[Button.inline("• Join Game •", f"HangJoin:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Hangman Duel 🔤",
                                              text=client.getstrings(STRINGS)["creategame"], buttons=buttons)])


@client.Callback(data=r"HangJoin\:(.*)", onlysubs=False)
async def joinhang(event):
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
    await event.edit(text=render(game), buttons=keyboard(game_id, game))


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
    else:
        game["turn"] = game["player2"] if event.sender_id == game["player1"] else game["player1"]
    wrong = len([c for c in game["guessed"] if c not in game["word"]])
    found = all(c in game["guessed"] for c in game["word"])
    if found or wrong >= MAX_WRONG:
        games.pop(game_id, None)
        STORE.save(games)
        s1, s2 = game["score"][str(game["player1"])], game["score"][str(game["player2"])]
        result = "**🤝 It's A Draw!**" if s1 == s2 else f"**🎉 Winner:** {mention(game['player1'] if s1 > s2 else game['player2'])}"
        return await event.edit(text=strings["end"].format(score(game), game["word"], result))
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))
