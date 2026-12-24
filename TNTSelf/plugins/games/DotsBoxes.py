from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby, FIRST_MOVE, first_player
import secrets

__NAME__ = "Dots And Boxes"
__INFO__ = {
    "Help": "To Create Dots And Boxes Game And Play With Friends!",
    "Commands": {
        "{CMD}GMDots": {
            "Help": "To Play Dots And Boxes",
            "Note": "Players Take Turns Drawing Lines. Closing The Fourth Side Of A Box Scores It And Gives Another Turn. Most Boxes Wins."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**֍ Dots And Boxes**\n\n🔴 {} : `{}`\n🔵 {} : `{}`\n\n**{STR} Turn:** {} {}",
    "end": "**֍ Dots And Boxes Is Ended!**\n\n🔴 {} : `{}`\n🔵 {} : `{}`\n\n{}",
    "winner": "**֍ Winner:** {}",
    "draw": "**֍ It's A Draw!**",
}

STORE = Store("DOTS_GAMES")
MARKS = ("🔴", "🔵")
# The board is a (2n+1) x (2n+1) grid: dots on even/even, boxes on odd/odd, lines elsewhere.
# Telegram allows 8 buttons per row, so n is at most 3.


def keyboard(game_id, game):
    size = 2 * int(game["settings"]["size"]) + 1
    rows = []
    for r in range(size):
        row = []
        for c in range(size):
            key = f"{r},{c}"
            if r % 2 == 0 and c % 2 == 0:
                label = "•"
            elif r % 2 and c % 2:
                owner = game["boxes"].get(key)
                label = MARKS[owner] if owner is not None else " "
            elif key in game["lines"]:
                label = "➖" if r % 2 == 0 else "❘"
            else:
                label = "·"
            row.append(Button.inline(label if label.strip() else "⠀", f"DotsLine:{game_id}:{r}:{c}"))
        rows.append(row)
    return rows


def scores(game):
    values = list(game["boxes"].values())
    return values.count(0), values.count(1)


def turn_index(game):
    return 0 if game["turn"] == game["player1"] else 1


def render(game):
    first, second = scores(game)
    return client.getstrings(STRINGS)["board"].format(
        mention(game["player1"]), first, mention(game["player2"]), second,
        MARKS[turn_index(game)], mention(game["turn"]))


@client.Command(command="GMDots")
async def dotsgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "DotsGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="DotsGAME")
async def inlinedots(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"lines": [], "boxes": {}, "turn": None})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Dots And Boxes 🔲")])


async def startdots(event, games, game_id, game):
    game["turn"] = first_player(game)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))


LOBBY = Lobby("Dots", "Dots And Boxes", "🔲", [
    ("size", "Boxes Per Side", [3, 2]),
    FIRST_MOVE,
], STORE.load, STORE.save, startdots)


@client.Callback(data=r"DotsLine\:(.*)\:(\d+)\:(\d+)", onlysubs=False)
async def drawline(event):
    game_id = event.data_match.group(1).decode("utf-8")
    r, c = int(event.data_match.group(2)), int(event.data_match.group(3))
    games = STORE.load()
    game = games.get(game_id)
    strings = client.getstrings(STRINGS)
    if not game or not game.get("turn"):
        return await event.edit(strings["notgame"])
    if event.sender_id not in (game["player1"], game["player2"]):
        return await event.answer(strings["notplayer"], alert=True)
    if event.sender_id != game["turn"]:
        return await event.answer(strings["notturn"], alert=True)
    key = f"{r},{c}"
    if (r + c) % 2 == 0 or key in game["lines"]:
        return await event.answer("🚫")
    game["lines"].append(key)
    count = int(game["settings"]["size"])
    size = 2 * count + 1
    scored = False
    for br, bc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
        if not (0 <= br < size and 0 <= bc < size and br % 2 and bc % 2):
            continue
        sides = (f"{br - 1},{bc}", f"{br + 1},{bc}", f"{br},{bc - 1}", f"{br},{bc + 1}")
        if f"{br},{bc}" not in game["boxes"] and all(s in game["lines"] for s in sides):
            game["boxes"][f"{br},{bc}"] = turn_index(game)
            scored = True
    if len(game["boxes"]) >= count * count:
        games.pop(game_id, None)
        STORE.save(games)
        first, second = scores(game)
        if first == second:
            result = strings["draw"]
        else:
            result = strings["winner"].format(mention(game["player1"] if first > second else game["player2"]))
        text = strings["end"].format(mention(game["player1"]), first, mention(game["player2"]), second, result)
        if first == second:
            text += economy.draw(game, "Dots And Boxes")
        else:
            text += economy.duel(game, game["player1" if first > second else "player2"], "Dots And Boxes")
        return await event.edit(text=text, buttons=keyboard(game_id, game))
    if not scored:
        game["turn"] = game["player2"] if game["turn"] == game["player1"] else game["player1"]
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))
