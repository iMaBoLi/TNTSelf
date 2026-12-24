from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby, FIRST_MOVE, first_player
import random
import secrets
import time

__NAME__ = "Memory Match"
__INFO__ = {
    "Help": "To Create Memory Match Game And Play With Friends!",
    "Commands": {
        "{CMD}GMMemory": {
            "Help": "To Play Memory Match",
            "Note": "Before Starting The Host Sets The Grid Size, Who Goes First And Whether A Match Gives An Extra Turn. Flip Two Cards; Matches Score A Point."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Memory Match Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**֍ Memory Match**\n\n{}\n\n**{STR} Turn:** {}",
    "win": "**֍ Memory Match Is Ended!**\n\n{}\n\n**֍ Winner:** {}",
    "draw": "**֍ Memory Match Is Ended!**\n\n{}\n\n**֍ It's A Draw!**",
}

STORE = Store("MEMORY_GAMES")
EMOJIS = ["🐶", "🐱", "🦊", "🐼", "🐸", "🦁", "🐵", "🐙", "🐯", "🐰", "🐨", "🐔"]
GRIDS = {"4x4": (4, 4), "3x4": (3, 4), "2x4": (2, 4), "4x5": (4, 5), "5x4": (5, 4), "6x4": (6, 4)}
HIDDEN, EMPTY = "❓", "✅"


def score(game):
    p1, p2 = str(game["player1"]), str(game["player2"])
    return f"{mention(p1)} : **{game['score'][p1]}**   |   {mention(p2)} : **{game['score'][p2]}**"


def keyboard(game_id, game, reveal_all=False):
    rows = []
    n_rows, n_cols = GRIDS[game["settings"]["grid"]]
    for r in range(n_rows):
        row = []
        for c in range(n_cols):
            i = r * n_cols + c
            if game["cells"][i] == "x":
                label = EMPTY
            elif i in game["open"] or reveal_all:
                label = game["cards"][i]
            else:
                label = HIDDEN
            row.append(Button.inline(label, f"MemFlip:{game_id}:{i}"))
        rows.append(row)
    return rows


def render(game):
    return client.getstrings(STRINGS)["board"].format(score(game), mention(game["turn"]))


@client.Command(command="GMMemory")
async def memorygame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "MemoryGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="MemoryGAME")
async def inlinememory(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"score": {}})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Memory Match 🧠")])


async def startmemory(event, games, game_id, game):
    n_rows, n_cols = GRIDS[game["settings"]["grid"]]
    pairs = n_rows * n_cols // 2
    cards = EMOJIS[:pairs] * 2
    random.shuffle(cards)
    game.update({"cards": cards, "cells": ["."] * (n_rows * n_cols), "open": [],
                 "score": {str(game["player1"]): 0, str(game["player2"]): 0}, "turn": first_player(game)})
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))


LOBBY = Lobby("Mem", "Memory Match", "🧠", [
    ("grid", "Grid (Rows x Cols)", list(GRIDS)),
    ("match", "On Match", ["Extra Turn", "Pass Turn"]),
    FIRST_MOVE,
], STORE.load, STORE.save, startmemory)


@client.Callback(data=r"MemFlip\:(.*)\:(\d+)", onlysubs=False)
async def flipmemory(event):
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
    if game["cells"][index] == "x" or index in game["open"]:
        return await event.answer("🚫", alert=False)
    game["open"].append(index)
    if len(game["open"]) < 2:
        STORE.save(games)
        return await event.edit(text=render(game), buttons=keyboard(game_id, game))
    a, b = game["open"]
    if game["cards"][a] == game["cards"][b]:
        game["cells"][a] = game["cells"][b] = "x"
        game["score"][str(event.sender_id)] += 1
        game["open"] = []
        if game["settings"]["match"] == "Pass Turn" and "." in game["cells"]:
            game["turn"] = game["player2"] if event.sender_id == game["player1"] else game["player1"]
        if "." not in game["cells"]:
            games.pop(game_id, None)
            STORE.save(games)
            s1, s2 = (game["score"][str(game["player1"])], game["score"][str(game["player2"])])
            if s1 == s2:
                return await event.edit(text=strings["draw"].format(score(game)) + economy.draw(game, "Memory Match"))
            return await event.edit(text=strings["win"].format(
                score(game), mention(game["player1"] if s1 > s2 else game["player2"]))
                + economy.duel(game, game["player1" if s1 > s2 else "player2"], "Memory Match"))
        STORE.save(games)
        return await event.edit(text=render(game), buttons=keyboard(game_id, game))
    # Mismatch: show both cards, then pass the turn.
    shown = keyboard(game_id, game)
    game["open"] = []
    game["turn"] = game["player2"] if event.sender_id == game["player1"] else game["player1"]
    STORE.save(games)
    await event.edit(text=render(game), buttons=shown)
    await event.answer("❌ No Match! Next Player.")
