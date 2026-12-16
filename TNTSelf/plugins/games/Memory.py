from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention
import random
import secrets
import time

__NAME__ = "Memory Match"
__INFO__ = {
    "Help": "To Create Memory Match Game And Play With Friends!",
    "Commands": {
        "{CMD}GMMemory": {
            "Help": "To Play Memory Match",
            "Note": "A 4x4 board of hidden emojis. Flip two cards per turn; a pair scores a point and keeps your turn."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Memory Match Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**🧠 Memory Match**\n\n{}\n\n**{STR} Turn:** {}",
    "win": "**🧠 Memory Match Is Ended!**\n\n{}\n\n**🎉 Winner:** {}",
    "draw": "**🧠 Memory Match Is Ended!**\n\n{}\n\n**🤝 It's A Draw!**",
}

STORE = Store("MEMORY_GAMES")
EMOJIS = ["🐶", "🐱", "🦊", "🐼", "🐸", "🦁", "🐵", "🐙"]
HIDDEN, EMPTY = "❓", "✅"


def score(game):
    p1, p2 = str(game["player1"]), str(game["player2"])
    return f"{mention(p1)} : **{game['score'][p1]}**   |   {mention(p2)} : **{game['score'][p2]}**"


def keyboard(game_id, game, reveal_all=False):
    rows = []
    for r in range(4):
        row = []
        for c in range(4):
            i = r * 4 + c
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
    cards = EMOJIS * 2
    random.shuffle(cards)
    games = STORE.load()
    games[game_id] = {"player1": event.sender_id, "player2": None, "cards": cards, "cells": ["."] * 16,
                      "open": [], "score": {}, "turn": event.sender_id, "created": time.time()}
    STORE.save(games)
    buttons = [[Button.inline("• Join Game •", f"MemJoin:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Memory Match 🧠",
                                              text=client.getstrings(STRINGS)["creategame"], buttons=buttons)])


@client.Callback(data=r"MemJoin\:(.*)", onlysubs=False)
async def joinmemory(event):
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
        if "." not in game["cells"]:
            games.pop(game_id, None)
            STORE.save(games)
            s1, s2 = (game["score"][str(game["player1"])], game["score"][str(game["player2"])])
            if s1 == s2:
                return await event.edit(text=strings["draw"].format(score(game)))
            return await event.edit(text=strings["win"].format(
                score(game), mention(game["player1"] if s1 > s2 else game["player2"])))
        STORE.save(games)
        return await event.edit(text=render(game), buttons=keyboard(game_id, game))
    # Mismatch: show both cards, then pass the turn.
    shown = keyboard(game_id, game)
    game["open"] = []
    game["turn"] = game["player2"] if event.sender_id == game["player1"] else game["player1"]
    STORE.save(games)
    await event.edit(text=render(game), buttons=shown)
    await event.answer("❌ No Match! Next Player.")
