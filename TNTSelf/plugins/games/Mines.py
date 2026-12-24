from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby, FIRST_MOVE, first_player
import random
import secrets
import time

__NAME__ = "Mines Duel"
__INFO__ = {
    "Help": "To Create Mines Duel Game And Play With Friends!",
    "Commands": {
        "{CMD}GMMines": {
            "Help": "To Play Mines Duel",
            "Note": "Before Starting The Host Sets The Grid Size, Number Of Mines And Who Goes First. Players Take Turns Opening Cells; Whoever Opens A Mine Loses."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Mines Duel Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**֍ Mines Duel**\n\n{} ✖ {}\n\n**֍ Safe Cells Left:** `{}`\n**{STR} Turn:** {}",
    "lose": "**֍ Mines Duel Is Ended!**\n\n{} Opened A Mine!\n\n**֍ Winner:** {}",
    "clear": "**֍ Mines Duel Is Ended!**\n\nAll Safe Cells Are Open!\n\n**֍ It's A Draw!**",
}

STORE = Store("MINES_GAMES")


def dims(game):
    size = int(game["settings"]["size"])
    return size, min(int(game["settings"]["mines"]), size * size - 2)



def keyboard(game_id, game, reveal=False):
    rows = []
    size, _ = dims(game)
    for r in range(size):
        row = []
        for c in range(size):
            i = r * size + c
            if i in game["opened"]:
                label = "🟩"
            elif reveal and i in game["mines"]:
                label = "💣"
            else:
                label = "⬜"
            row.append(Button.inline(label, f"MineOpen:{game_id}:{i}"))
        rows.append(row)
    return rows


def render(game):
    size, mines = dims(game)
    return client.getstrings(STRINGS)["board"].format(
        mention(game["player1"]), mention(game["player2"]),
        size * size - mines - len(game["opened"]), mention(game["turn"]))


@client.Command(command="GMMines")
async def minesgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "MinesGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="MinesGAME")
async def inlinemines(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"mines": [], "opened": [], "turn": None})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Mines Duel 💣")])


async def startmines(event, games, game_id, game):
    size, mines = dims(game)
    game["mines"] = random.sample(range(size * size), mines)
    game["turn"] = first_player(game)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))


LOBBY = Lobby("Mine", "Mines Duel", "💣", [
    ("size", "Grid Size", [5, 3, 4, 6, 7, 8]),
    ("mines", "Mines", [6, 2, 3, 4, 5, 8, 10, 12, 15]),
    FIRST_MOVE,
], STORE.load, STORE.save, startmines)


@client.Callback(data=r"MineOpen\:(.*)\:(\d+)", onlysubs=False)
async def openmines(event):
    game_id = event.data_match.group(1).decode("utf-8")
    index = int(event.data_match.group(2))
    games = STORE.load()
    game = games.get(game_id)
    strings = client.getstrings(STRINGS)
    if not game:
        return await event.edit(strings["notgame"])
    if event.sender_id not in (game["player1"], game["player2"]):
        return await event.answer(strings["notplayer"], alert=True)
    if event.sender_id != game["turn"]:
        return await event.answer(strings["notturn"], alert=True)
    if index in game["opened"]:
        return await event.answer("🚫")
    if index in game["mines"]:
        games.pop(game_id, None)
        STORE.save(games)
        other = game["player2"] if event.sender_id == game["player1"] else game["player1"]
        return await event.edit(text=strings["lose"].format(mention(event.sender_id), mention(other))
                                + economy.duel(game, other, "Mines"),
                                buttons=keyboard(game_id, game, reveal=True))
    game["opened"].append(index)
    size, mines = dims(game)
    if len(game["opened"]) >= size * size - mines:
        games.pop(game_id, None)
        STORE.save(games)
        return await event.edit(text=strings["clear"] + economy.draw(game, "Mines"),
                                buttons=keyboard(game_id, game, reveal=True))
    game["turn"] = game["player2"] if event.sender_id == game["player1"] else game["player1"]
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))
