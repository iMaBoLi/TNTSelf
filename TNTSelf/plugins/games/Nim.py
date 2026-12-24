from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention, Lobby, FIRST_MOVE, first_player
import secrets
import time

__NAME__ = "Nim"
__INFO__ = {
    "Help": "To Create Nim Sticks Game And Play With Friends!",
    "Commands": {
        "{CMD}GMNim": {
            "Help": "To Play Nim Sticks",
            "Note": "Before Starting The Host Sets The Number Of Sticks, The Most You Can Take Per Turn, Who Takes The Last Stick And Who Goes First."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Nim Game Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**֍ Nim Sticks**\n\n{} ✖ {}\n\n{}\n\n**֍ Sticks Left:** `{}`\n**{STR} Turn:** {}",
    "win": "**֍ Nim Sticks Is Ended!**\n\n{} ✖ {}\n\n**֍ Winner:** {}\n**֍ Moves:** `{}`",
}

STORE = Store("NIM_GAMES")


def sticks(count):
    return ("🪵" * min(count, 60)) or "—"


def keyboard(game_id, left, maxtake):
    row = [Button.inline(f"Take {n}", f"NimTake:{game_id}:{n}") for n in range(1, maxtake + 1) if n <= left]
    return [row[:3], row[3:]] if len(row) > 3 else [row]


def render(game):
    rule = "Last Stick Wins" if game["settings"]["rule"] == "Last Wins" else "Last Stick Loses"
    return client.getstrings(STRINGS)["board"].format(
        mention(game["player1"]), mention(game["player2"]), sticks(game["left"]), game["left"],
        mention(game["turn"])) + f"\n**{client.STR} Rule:** {rule} · Max Take `{game['settings']['maxtake']}`"


@client.Command(command="GMNim")
async def nimgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "NimGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="NimGAME")
async def inlinenim(event):
    game_id = secrets.token_hex(nbytes=5)
    games = STORE.load()
    games[game_id] = LOBBY.new(event, {"left": 0, "turn": None, "moves": 0})
    STORE.save(games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Nim Sticks 🪵")])


async def startnim(event, games, game_id, game):
    game["left"] = int(game["settings"]["sticks"])
    game["turn"] = first_player(game)
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game["left"], int(game["settings"]["maxtake"])))


LOBBY = Lobby("Nim", "Nim Sticks", "🪵", [
    ("sticks", "Sticks", [21, 11, 15, 25, 31, 41, 51]),
    ("maxtake", "Max Take", [3, 2, 4, 5]),
    ("rule", "Rule", ["Last Wins", "Last Loses"]),
    FIRST_MOVE,
], STORE.load, STORE.save, startnim)


@client.Callback(data=r"NimTake\:(.*)\:(\d+)", onlysubs=False)
async def takenim(event):
    game_id = event.data_match.group(1).decode("utf-8")
    amount = int(event.data_match.group(2))
    games = STORE.load()
    game = games.get(game_id)
    strings = client.getstrings(STRINGS)
    if not game:
        return await event.edit(strings["notgame"])
    if event.sender_id not in (game["player1"], game["player2"]):
        return await event.answer(strings["notplayer"], alert=True)
    if event.sender_id != game["turn"]:
        return await event.answer(strings["notturn"], alert=True)
    maxtake = int(game["settings"]["maxtake"])
    if not 1 <= amount <= min(maxtake, game["left"]):
        return await event.answer("🚫", alert=True)
    game["left"] -= amount
    game["moves"] += 1
    if game["left"] == 0:
        games.pop(game_id, None)
        STORE.save(games)
        other = game["player2"] if event.sender_id == game["player1"] else game["player1"]
        winner = event.sender_id if game["settings"]["rule"] == "Last Wins" else other
        return await event.edit(text=strings["win"].format(
            mention(game["player1"]), mention(game["player2"]), mention(winner), game["moves"])
            + economy.duel(game, winner, "Nim"))
    game["turn"] = game["player2"] if event.sender_id == game["player1"] else game["player1"]
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game["left"], maxtake))
