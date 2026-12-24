from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby, FIRST_MOVE, first_player
import random
import secrets

__NAME__ = "Battleship Duel"
__INFO__ = {
    "Help": "To Create Battleship Duel Game And Play With Friends!",
    "Commands": {
        "{CMD}GMBattle": {
            "Help": "To Play Battleship Duel",
            "Note": "Before Starting The Host Sets The Grid Size, Whether A Hit Gives An Extra Shot, And Who Goes First. Fleets Are Placed Automatically And Hidden. On Your Turn, Fire At One Cell Of The Enemy Grid. Hit All Enemy Ship Cells To Win."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Battleship Duel Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "already": "🚫 You Already Fired At This Cell!",
    "board": "**֍ Battleship Duel** ({})\n\n{} ✖ {}\n\n**֍ {}'s Enemy Waters** ({})\n{}\n\n**֍ Hits:** {} `{}/{}`  |  {} `{}/{}`\n",
    "turn": "**{STR} Turn:** {}",
    "hit": "💥 Hit!",
    "miss": "🌊 Miss!",
    "win": "**֍ Battleship Duel Is Ended!**\n\n{} ✖ {}\n\n**֍ {}** Sank The Whole Enemy Fleet!\n\n{}\n\n**֍ Winner:** {}",
}

STORE = Store("BATTLE_GAMES")
FLEETS = {5: [2, 2, 3], 6: [2, 2, 3, 3], 7: [2, 2, 3, 3, 4]}


def place_fleet(size, lengths):
    for _ in range(500):
        cells, ok = set(), True
        for length in lengths:
            for _ in range(100):
                horizontal = random.choice([True, False])
                if horizontal:
                    r, c = random.randint(0, size - 1), random.randint(0, size - length)
                    ship = {(r, c + i) for i in range(length)}
                else:
                    r, c = random.randint(0, size - length), random.randint(0, size - 1)
                    ship = {(r + i, c) for i in range(length)}
                if not (ship & cells):
                    cells |= ship
                    break
            else:
                ok = False
                break
        if ok:
            return sorted(r * size + c for r, c in cells)
    raise RuntimeError("Could Not Place Fleet")


def board_size(game):
    return int(game["settings"]["size"].split("x")[0])


def fleet_cells(game, pid):
    """Ship cells of a player as flat indexes (row * size + column).

    Games saved by an older version stored [row, column] pairs; convert those too.
    """
    size = board_size(game)
    return [c[0] * size + c[1] if isinstance(c, (list, tuple)) else c for c in game["boards"][pid]["cells"]]


def render(game):
    strings = client.getstrings(STRINGS)
    size = board_size(game)
    turn = str(game["turn"])
    other = str(game["player2"] if game["turn"] == game["player1"] else game["player1"])
    shots = set(game["shots"][turn])
    enemy = set(fleet_cells(game, other))
    lines = []
    for r in range(size):
        row = []
        for c in range(size):
            i = r * size + c
            row.append("💥" if i in shots and i in enemy else "🌊" if i in shots else "⬜")
        lines.append("".join(row))
    p1, p2 = str(game["player1"]), str(game["player2"])
    h1 = len(set(game["shots"][p1]) & set(fleet_cells(game, p2)))
    h2 = len(set(game["shots"][p2]) & set(fleet_cells(game, p1)))
    text = strings["board"].format(
        game["settings"]["size"], mention(game["player1"]), mention(game["player2"]),
        mention(other), mention(game["turn"]), "\n".join(lines),
        mention(p1), h1, len(fleet_cells(game, p2)), mention(p2), h2, len(fleet_cells(game, p1)))
    return text + strings["turn"].format(mention(game["turn"]))


def keyboard(game_id, game):
    size = board_size(game)
    rows = []
    for r in range(size):
        rows.append([Button.inline(str(r * size + c + 1), f"BattleFire:{game_id}:{r * size + c}")
                     for c in range(size)])
    return rows


@client.Command(command="GMBattle")
async def battlegame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "BattleGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="BattleGAME")
async def inlinebattle(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"boards": {}, "shots": {}, "turn": None})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Battleship Duel 🚢")])


async def startbattle(event, games, game_id, game):
    size = board_size(game)
    p1, p2 = str(game["player1"]), str(game["player2"])
    game["boards"] = {p1: {"cells": place_fleet(size, FLEETS[size])},
                      p2: {"cells": place_fleet(size, FLEETS[size])}}
    game["shots"] = {p1: [], p2: []}
    game["turn"] = first_player(game)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))


LOBBY = Lobby("Battle", "Battleship Duel", "🚢", [
    ("size", "Grid Size", ["5x5", "6x6", "7x7"]),
    ("onhit", "On Hit", ["Extra Shot", "Pass Turn"]),
    FIRST_MOVE,
], STORE.load, STORE.save, startbattle)


@client.Callback(data=r"BattleFire\:(.*)\:(\d+)", onlysubs=False)
async def firebattle(event):
    game_id = event.data_match.group(1).decode("utf-8")
    index = int(event.data_match.group(2))
    games = STORE.load()
    game = games.get(game_id)
    strings = client.getstrings(STRINGS)
    if not game:
        return await event.edit(strings["notgame"])
    pid = str(event.sender_id)
    if pid not in (str(game["player1"]), str(game["player2"])):
        return await event.answer(strings["notplayer"], alert=True)
    if event.sender_id != game["turn"]:
        return await event.answer(strings["notturn"], alert=True)
    if index in game["shots"][pid]:
        return await event.answer(strings["already"], alert=True)
    other = str(game["player2"] if event.sender_id == game["player1"] else game["player1"])
    enemy = set(fleet_cells(game, other))
    game["shots"][pid].append(index)
    hit = index in enemy
    won = len(set(game["shots"][pid]) & enemy) >= len(enemy)
    if won:
        games.pop(game_id, None)
        STORE.save(games)
        size = board_size(game)
        lines = []
        for r in range(size):
            row = []
            for c in range(size):
                i = r * size + c
                row.append("💥" if i in game["shots"][pid] and i in enemy
                           else "🚢" if i in enemy else "🌊" if i in game["shots"][pid] else "⬜")
            lines.append("".join(row))
        text = strings["win"].format(mention(game["player1"]), mention(game["player2"]),
                                     mention(event.sender_id), "\n".join(lines), mention(event.sender_id))
        return await event.edit(text=text + economy.duel(game, event.sender_id, "Battleship"))
    if not (hit and game["settings"]["onhit"] == "Extra Shot"):
        game["turn"] = game["player2"] if event.sender_id == game["player1"] else game["player1"]
    STORE.save(games)
    await event.answer(strings["hit"] if hit else strings["miss"], alert=True)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))
