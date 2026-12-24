from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Lobby, FIRST_MOVE, first_player
import random
import secrets
import time

__NAME__ = "Doz"
__INFO__ = {
    "Help": "To Create Doz Game And Play With Friends!",
    "Commands": {
        "{CMD}GMDoz": {
            "Help": "To Play Doz Game",
            "Note": "Tic-tac-toe For Two Players. The First Mover Is Random, The Winning Line Is Highlighted, And Either Player Can Resign."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New Doz Game Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "startgame": "**֍ The New Doz Game Is Started!**\n\n**{STR} Players:**\n\n{} : ( ❌ )\n{} : ( ⭕ )\n\n**{STR} Its** ( {} - {} ) **Turn!**",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notturn": "🚫 Its Not Your Turn!",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notcell": "🚫 This Cell Is Already Taken!",
    "wingame": "**{STR} The Doz Game Is Ended!**\n\n**֍ Player** ( {} - `{}` ) **Wins!**",
    "resigned": "**{STR} The Doz Game Is Ended!**\n\n**֍ Player** ( {} ) **Resigned!**\n**֍ Winner:** ( {} - `{}` )",
    "drawgame": "**{STR} The Doz Game Is Ended!**\n\n**֍ Its A Draw!**",
    "turngame": "`{STR} Next Move . . .`\n\n**{STR} Its** ( {} - `{}` ) **Turn!**\n**{STR} Moves:** `{}`",
    "fillcell": "{STR} This Cell Is Already Filled!",
    "notmove": "{STR} The Game Is Ended Or Not Found!",
}

KEY = "DOZ_GAMES"
MAX_AGE = 6 * 3600


def mention(user_id):
    return f"[{user_id}](tg://user?id={user_id})"


def load_games(event):
    games = client.DB.get_key(KEY) or {}
    limit = time.time() - MAX_AGE
    return {key: game for key, game in games.items() if game.get("created", time.time()) >= limit}


def save_games(event, games):
    client.DB.set_key(KEY, games)


def win_length(game):
    return min(int(game["settings"]["win"]), int(game["settings"]["size"]))


def winning_line(board, piece, need=None):
    """Cells of the first winning run of `need` pieces for `piece`, or None."""
    size = len(board)
    need = need or min(3, size)
    for row in range(size):
        for col in range(size):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                cells = [(row + dr * i, col + dc * i) for i in range(need)]
                if all(0 <= r < size and 0 <= c < size and board[r][c] == piece for r, c in cells):
                    return cells
    return None


def check_winner(board, piece, need=None):
    return winning_line(board, piece, need) is not None


def create_board_buttons(event, game_id, complete=False, line=None):
    games = load_games(event)
    game = games[game_id]
    size = len(game["board"])
    buttons = []
    for row in range(size):
        cells = []
        for col in range(size):
            cell = game["board"][row][col]
            if complete:
                label = f"✅{cell}" if line and (row, col) in line else cell
                cells.append(Button.inline(label, "NotMove"))
            elif cell == " ":
                cells.append(Button.inline(" ", f"MoveDozGame:{game_id}:{row}:{col}"))
            else:
                cells.append(Button.inline(cell, "FillCell"))
        buttons.append(cells)
    if not complete:
        buttons.append([Button.inline("🏳️ Resign", f"ResignDozGame:{game_id}")])
    return buttons


@client.Command(command="GMDoz")
async def dozgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "DozGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="DozGAME")
async def inpinedozgame(event):
    game_id = secrets.token_hex(nbytes=5)
    games = load_games(event)
    games[game_id] = LOBBY.new(event, {"board": None, "turn": None, "moves": 0})
    save_games(event, games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - Doz Game 🎮")])


async def startdoz(event, games, game_id, game):
    size = int(game["settings"]["size"])
    game["board"] = [[" "] * size for _ in range(size)]
    game["turn"] = first_player(game)
    game["players"] = {str(game["player1"]): "❌", str(game["player2"]): "⭕"}
    save_games(event, games)
    text = client.getstrings(STRINGS)["startgame"].format(mention(game["player1"]), mention(game["player2"]),
                                                          mention(game["turn"]), game["players"][str(game["turn"])])
    text += f"\n**{client.STR} Board:** `{size}x{size}` · **Win:** `{win_length(game)}` In A Row"
    await event.edit(text=text, buttons=create_board_buttons(event, game_id))


LOBBY = Lobby("Doz", "Doz", "🎮", [
    ("size", "Board Size", [3, 4, 5, 6]),
    ("win", "Win Length", [3, 4, 5]),
    FIRST_MOVE,
], lambda: load_games(None), lambda games: save_games(None, games), startdoz,
    note="Win Length Is Limited By The Board Size.")


@client.Callback(data=r"MoveDozGame\:(.*)\:(.*)\:(.*)", onlysubs=False)
async def movedozgame(event):
    game_id = event.data_match.group(1).decode("utf-8")
    row = int(event.data_match.group(2).decode("utf-8"))
    col = int(event.data_match.group(3).decode("utf-8"))
    games = load_games(event)
    if game_id not in games:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    game = games[game_id]
    player_id = str(event.sender_id)
    if player_id not in game.get("players", {}):
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    if player_id != str(game["turn"]):
        return await event.answer(client.getstrings(STRINGS)["notturn"], alert=True)
    size = len(game["board"])
    if not (0 <= row < size and 0 <= col < size) or game["board"][row][col] != " ":
        return await event.answer(client.getstrings(STRINGS)["notcell"], alert=True)
    symbol = game["players"][player_id]
    game["board"][row][col] = symbol
    game["moves"] += 1
    line = winning_line(game["board"], symbol, win_length(game))
    if line:
        save_games(event, games)
        text = client.getstrings(STRINGS)["wingame"].format(mention(event.sender_id), symbol)
        buttons = create_board_buttons(event, game_id, complete=True, line=line)
        games.pop(game_id, None)
        save_games(event, games)
        return await event.edit(text=text + economy.duel(game, event.sender_id, "Doz"), buttons=buttons)
    if game["moves"] == len(game["board"]) ** 2:
        save_games(event, games)
        buttons = create_board_buttons(event, game_id, complete=True)
        games.pop(game_id, None)
        save_games(event, games)
        return await event.edit(client.getstrings(STRINGS)["drawgame"] + economy.draw(game, "Doz"), buttons=buttons)
    game["turn"] = game["player2"] if str(game["turn"]) == str(game["player1"]) else game["player1"]
    save_games(event, games)
    text = client.getstrings(STRINGS)["turngame"].format(mention(game["turn"]), game["players"][str(game["turn"])], game["moves"])
    await event.edit(text=text, buttons=create_board_buttons(event, game_id))


@client.Callback(data=r"ResignDozGame\:(.*)", onlysubs=False)
async def resigndozgame(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = load_games(event)
    game = games.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    player_id = str(event.sender_id)
    if player_id not in game.get("players", {}):
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    winner = game["player2"] if player_id == str(game["player1"]) else game["player1"]
    buttons = create_board_buttons(event, game_id, complete=True)
    games.pop(game_id, None)
    save_games(event, games)
    text = client.getstrings(STRINGS)["resigned"].format(mention(event.sender_id), mention(winner), game["players"][str(winner)])
    await event.edit(text=text + economy.duel(game, winner, "Doz"), buttons=buttons)


@client.Callback(data="FillCell", onlysubs=False)
async def fillcelldoz(event):
    await event.answer(client.getstrings(STRINGS)["fillcell"], alert=True)


@client.Callback(data="NotMove", onlysubs=False)
async def notmovedoz(event):
    await event.answer(client.getstrings(STRINGS)["notmove"], alert=True)
