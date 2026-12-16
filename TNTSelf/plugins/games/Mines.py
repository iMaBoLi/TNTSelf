from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Store, mention
import random
import secrets
import time

__NAME__ = "Mines Duel"
__INFO__ = {
    "Help": "To Create Mines Duel Game And Play With Friends!",
    "Commands": {
        "{CMD}GMMines": {
            "Help": "To Play Mines Duel",
            "Note": "5x5 board with 6 hidden mines. Players open cells in turn; whoever opens a mine loses."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Mines Duel Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notturn": "⏳ Wait For Your Turn!",
    "board": "**💣 Mines Duel**\n\n{} ✖ {}\n\n**Safe Cells Left:** `{}`\n**{STR} Turn:** {}",
    "lose": "**💣 Mines Duel Is Ended!**\n\n{} Opened A Mine!\n\n**🎉 Winner:** {}",
    "clear": "**💣 Mines Duel Is Ended!**\n\nAll Safe Cells Are Open!\n\n**🤝 It's A Draw!**",
}

STORE = Store("MINES_GAMES")
SIZE, MINES = 5, 6


def keyboard(game_id, game, reveal=False):
    rows = []
    for r in range(SIZE):
        row = []
        for c in range(SIZE):
            i = r * SIZE + c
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
    return client.getstrings(STRINGS)["board"].format(
        mention(game["player1"]), mention(game["player2"]),
        SIZE * SIZE - MINES - len(game["opened"]), mention(game["turn"]))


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
    games[game_id] = {"player1": event.sender_id, "player2": None, "mines": random.sample(range(SIZE * SIZE), MINES),
                      "opened": [], "turn": event.sender_id, "created": time.time()}
    STORE.save(games)
    buttons = [[Button.inline("• Join Game •", f"MineJoin:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Mines Duel 💣",
                                              text=client.getstrings(STRINGS)["creategame"], buttons=buttons)])


@client.Callback(data=r"MineJoin\:(.*)", onlysubs=False)
async def joinmines(event):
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
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))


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
        return await event.edit(text=strings["lose"].format(mention(event.sender_id), mention(other)),
                                buttons=keyboard(game_id, game, reveal=True))
    game["opened"].append(index)
    if len(game["opened"]) >= SIZE * SIZE - MINES:
        games.pop(game_id, None)
        STORE.save(games)
        return await event.edit(text=strings["clear"], buttons=keyboard(game_id, game, reveal=True))
    game["turn"] = game["player2"] if event.sender_id == game["player1"] else game["player1"]
    STORE.save(games)
    await event.edit(text=render(game), buttons=keyboard(game_id, game))
