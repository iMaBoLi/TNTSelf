from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby, FIRST_MOVE, first_player
import random
import secrets
import time
from TNTSelf.functions.strings import themed

__NAME__ = "Blackjack Duel"
__INFO__ = {
    "Help": "To Create Blackjack Duel Game And Play With Friends!",
    "Commands": {
        "{CMD}GMBlackjack": {
            "Help": "To Play Blackjack Duel",
            "Note": "Before Starting The Host Sets The Target Number (21 By Default), The Starting Cards And Who Goes First. Draw Cards To Get Closest To The Target Without Going Over. Hit To Draw, Stand To Stop. Going Over Loses."
                    "Going Over 21 Loses."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Blackjack Duel Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**֍ Blackjack Duel**\n\n{}\n\n**{STR} Turn:** {}",
    "end": "**֍ Blackjack Duel Is Ended!**\n\n{}\n\n{}",
}

STORE = Store("BLACKJACK_GAMES")
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
SUITS = ["♠️", "♥️", "♦️", "♣️"]


def value(hand, target=21):
    total = sum(10 if r in ("J", "Q", "K") else 11 if r == "A" else int(r) for r in (c[0] for c in hand))
    aces = sum(1 for c in hand if c[0] == "A")
    while total > target and aces:
        total -= 10
        aces -= 1
    return total


def draw():
    return [random.choice(RANKS), random.choice(SUITS)]


def show(hand):
    return " ".join(f"`{c[0]}`{c[1]}" for c in hand)


def tval(game, hand):
    return value(hand, int(game["settings"]["target"]))


def table(game):
    lines = [f"**֍ Target:** **{game['settings']['target']}**"]
    for key in ("player1", "player2"):
        hand = game["hands"][str(game[key])]
        mark = " ✋" if str(game[key]) in game["stood"] else ""
        lines.append(f"{mention(game[key])}: {show(hand)} = **{tval(game, hand)}**{mark}")
    return "\n".join(lines)


def keyboard(game_id):
    return [[Button.inline("🃏 Hit", f"BJHit:{game_id}"), Button.inline("✋ Stand", f"BJStand:{game_id}")]]


def other(game, user_id):
    return game["player2"] if user_id == game["player1"] else game["player1"]


@client.Command(command="GMBlackjack")
async def bjgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "BlackjackGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="BlackjackGAME")
async def inlinebj(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"hands": {}, "stood": [], "turn": None})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Blackjack Duel 🃏")])


async def startbj(event, games, game_id, game):
    count = int(game["settings"]["cards"])
    game["hands"] = {str(game["player1"]): [draw() for _ in range(count)],
                     str(game["player2"]): [draw() for _ in range(count)]}
    game["turn"] = first_player(game)
    STORE.save(games)
    text = client.getstrings(STRINGS)["board"].format(table(game), mention(game["turn"]))
    await event.edit(text=text, buttons=keyboard(game_id))


LOBBY = Lobby("BJ", "Blackjack Duel", "🃏", [
    ("target", "Target Number", [21, 15, 31, 41]),
    ("cards", "Starting Cards", [2, 1, 3]),
    FIRST_MOVE,
], STORE.load, STORE.save, startbj)


async def finish(event, games, game_id, game):
    games.pop(game_id, None)
    STORE.save(games)
    target = int(game["settings"]["target"])
    v1, v2 = (tval(game, game["hands"][str(game[k])]) for k in ("player1", "player2"))
    if v1 > target and v2 > target or (v1 == v2 and v1 <= target):
        result = "**֍ It's A Draw!**"
    elif v1 > target or (v2 <= target and v2 > v1):
        result = f"**֍ Winner:** {mention(game['player2'])}"
    else:
        result = f"**֍ Winner:** {mention(game['player1'])}"
    if "Draw" in result:
        coins = economy.draw(game, "Blackjack")
    else:
        coins = economy.duel(game, game["player2" if str(game["player2"]) in result else "player1"], "Blackjack")
    await event.edit(text=client.getstrings(STRINGS)["end"].format(table(game), result) + coins)


async def advance(event, games, game_id, game):
    me = event.sender_id
    done = {str(game["player1"]), str(game["player2"])}
    busted = any(tval(game, game["hands"][k]) > int(game["settings"]["target"]) for k in done)
    if busted or set(game["stood"]) == done:
        return await finish(event, games, game_id, game)
    if str(other(game, me)) not in game["stood"]:
        game["turn"] = other(game, me)
    STORE.save(games)
    text = client.getstrings(STRINGS)["board"].format(table(game), mention(game["turn"]))
    await event.edit(text=text, buttons=keyboard(game_id))


def validate(event, game):
    strings = client.getstrings(STRINGS)
    if not game:
        return strings["notgame"], True
    if event.sender_id not in (game["player1"], game["player2"]):
        return strings["notplayer"], False
    if event.sender_id != game["turn"]:
        return strings["notturn"], False
    return None, False


@client.Callback(data=r"BJHit\:(.*)", onlysubs=False)
async def hitbj(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = STORE.load()
    game = games.get(game_id)
    error, ended = validate(event, game)
    if error:
        return await (event.edit(themed(error)) if ended else event.answer(error, alert=True))
    game["hands"][str(event.sender_id)].append(draw())
    await advance(event, games, game_id, game)


@client.Callback(data=r"BJStand\:(.*)", onlysubs=False)
async def standbj(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = STORE.load()
    game = games.get(game_id)
    error, ended = validate(event, game)
    if error:
        return await (event.edit(themed(error)) if ended else event.answer(error, alert=True))
    game["stood"].append(str(event.sender_id))
    await advance(event, games, game_id, game)
