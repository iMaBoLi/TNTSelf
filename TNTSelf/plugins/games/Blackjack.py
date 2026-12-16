from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention
import random
import secrets
import time

__NAME__ = "Blackjack Duel"
__INFO__ = {
    "Help": "To Create Blackjack Duel Game And Play With Friends!",
    "Commands": {
        "{CMD}GMBlackjack": {
            "Help": "To Play Blackjack Duel",
            "Note": "Each player draws cards trying to get closest to 21 without going over. Hit to draw, Stand to stop. "
                    "Going over 21 loses."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Blackjack Duel Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**🃏 Blackjack Duel**\n\n{}\n\n**{STR} Turn:** {}",
    "end": "**🃏 Blackjack Duel Is Ended!**\n\n{}\n\n{}",
}

STORE = Store("BLACKJACK_GAMES")
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
SUITS = ["♠️", "♥️", "♦️", "♣️"]


def value(hand):
    total = sum(10 if r in ("J", "Q", "K") else 11 if r == "A" else int(r) for r in (c[0] for c in hand))
    aces = sum(1 for c in hand if c[0] == "A")
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total


def draw():
    return [random.choice(RANKS), random.choice(SUITS)]


def show(hand):
    return " ".join(f"`{c[0]}`{c[1]}" for c in hand)


def table(game):
    lines = []
    for key in ("player1", "player2"):
        hand = game["hands"][str(game[key])]
        mark = " ✋" if str(game[key]) in game["stood"] else ""
        lines.append(f"{mention(game[key])}: {show(hand)} = **{value(hand)}**{mark}")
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
    games[game_id] = {"player1": event.sender_id, "player2": None, "hands": {}, "stood": [],
                      "turn": event.sender_id, "created": time.time()}
    STORE.save(games)
    buttons = [[Button.inline("• Join Game •", f"BJJoin:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Blackjack Duel 🃏",
                                              text=client.getstrings(STRINGS)["creategame"], buttons=buttons)])


@client.Callback(data=r"BJJoin\:(.*)", onlysubs=False)
async def joinbj(event):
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
    game["hands"] = {str(game["player1"]): [draw(), draw()], str(game["player2"]): [draw(), draw()]}
    STORE.save(games)
    text = client.getstrings(STRINGS)["board"].format(table(game), mention(game["turn"]))
    await event.edit(text=text, buttons=keyboard(game_id))


async def finish(event, games, game_id, game):
    games.pop(game_id, None)
    STORE.save(games)
    v1, v2 = (value(game["hands"][str(game[k])]) for k in ("player1", "player2"))
    if v1 > 21 and v2 > 21 or (v1 == v2 and v1 <= 21):
        result = "**🤝 It's A Draw!**"
    elif v1 > 21 or (v2 <= 21 and v2 > v1):
        result = f"**🎉 Winner:** {mention(game['player2'])}"
    else:
        result = f"**🎉 Winner:** {mention(game['player1'])}"
    await event.edit(text=client.getstrings(STRINGS)["end"].format(table(game), result))


async def advance(event, games, game_id, game):
    me = event.sender_id
    done = {str(game["player1"]), str(game["player2"])}
    busted = any(value(game["hands"][k]) > 21 for k in done)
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
        return await (event.edit(error) if ended else event.answer(error, alert=True))
    game["hands"][str(event.sender_id)].append(draw())
    await advance(event, games, game_id, game)


@client.Callback(data=r"BJStand\:(.*)", onlysubs=False)
async def standbj(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = STORE.load()
    game = games.get(game_id)
    error, ended = validate(event, game)
    if error:
        return await (event.edit(error) if ended else event.answer(error, alert=True))
    game["stood"].append(str(event.sender_id))
    await advance(event, games, game_id, game)
