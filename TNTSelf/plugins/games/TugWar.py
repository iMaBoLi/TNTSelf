from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby
import secrets
import time

__NAME__ = "Tug Of War"
__INFO__ = {
    "Help": "To Create Tug Of War Game And Play With Friends!",
    "Commands": {
        "{CMD}GMTug": {
            "Help": "To Play Tug Of War",
            "Note": "Before Starting The Host Sets The Rope Length And How Far Each Pull Moves It. Both Players Tap Pull As Fast As They Can; Drag The Rope To Your Side To Win."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Tug Of War Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "board": "**֍ Tug Of War**\n\n{} ✖ {}\n\n{}\n\n**{STR} Tap Pull Faster Than Your Rival!**",
    "win": "**֍ Tug Of War Is Ended!**\n\n{} ✖ {}\n\n{}\n\n**֍ Winner:** {}",
}

STORE = Store("TUG_GAMES", max_age=3600)


def rope(pos, limit):
    cells = ["▫️"] * (2 * limit + 1)
    cells[pos + limit] = "🚩"
    return "1️⃣ " + "".join(cells) + " 2️⃣"


def keyboard(game_id):
    return [[Button.inline("💪 Pull!", f"TugPull:{game_id}")]]


@client.Command(command="GMTug")
async def tuggame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "TugGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="TugGAME")
async def inlinetug(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"pos": 0})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Tug Of War 🪢")])


async def starttug(event, games, game_id, game):
    STORE.save(games)
    text = client.getstrings(STRINGS)["board"].format(mention(game["player1"]), mention(game["player2"]),
                                                     rope(0, int(game["settings"]["distance"])))
    await event.edit(text=text, buttons=keyboard(game_id))


LOBBY = Lobby("Tug", "Tug Of War", "🪢", [
    ("distance", "Distance To Win", [5, 3, 4, 7, 10, 15]),
    ("step", "Pull Strength", [1, 2, 3]),
], STORE.load, STORE.save, starttug)


@client.Callback(data=r"TugPull\:(.*)", onlysubs=False)
async def pulltug(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = STORE.load()
    game = games.get(game_id)
    strings = client.getstrings(STRINGS)
    if not game:
        return await event.edit(strings["notgame"])
    if event.sender_id not in (game["player1"], game["player2"]):
        return await event.answer(strings["notplayer"], alert=True)
    step = int(game["settings"]["step"])
    limit = int(game["settings"]["distance"])
    game["pos"] += -step if event.sender_id == game["player1"] else step
    game["pos"] = max(-limit, min(limit, game["pos"]))
    p1, p2 = mention(game["player1"]), mention(game["player2"])
    if abs(game["pos"]) >= limit:
        games.pop(game_id, None)
        STORE.save(games)
        return await event.edit(text=strings["win"].format(p1, p2, rope(game["pos"], limit), mention(event.sender_id))
                                + economy.duel(game, event.sender_id, "Tug Of War"))
    STORE.save(games)
    await event.edit(text=strings["board"].format(p1, p2, rope(game["pos"], limit)), buttons=keyboard(game_id))
