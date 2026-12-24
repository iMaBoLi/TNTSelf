from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Lobby, FIRST_MOVE, first_player
import random
import secrets
import time

__NAME__ = "4inARow"
__INFO__ = {
    "Help": "To Create 4-In-A-Row Game And Play With Friends!",
    "Commands": {
        "{CMD}GM4inARow": {
            "Help": "To Play 4-In-A-Row Game",
            "Note": "Drop Discs Into The Numbered Columns. Four In A Row Wins (The Winning Discs Are Marked), The Last Move Is Highlighted, And Either Player Can Resign."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**֍ The New 4-In-A-Row Game Is Created!**\n\n**{STR} Click The Button Below To Join To Game:**",
    "playself": "❌ You Cannot Play Against Yourself!",
    "startgame": "**֍ The New 4-In-A-Row Game Is Started!**\n\n**{STR} Players:**\n\n{} : ( `🔵` )\n{} : ( `🔴` )\n\n**{STR} Its** ( {} - `{}` ) **Turn!**\n\n{}",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notturn": "❌ Its Not Your Turn!",
    "notplayer": "❌ You Are Not Playing In This Game!",
    "fullcol": "❌ This Column Is Full!",
    "wingame": "**{STR} The 4-In-A-Row Game Is Ended!**\n\n**֍ Player** ( {} - `{}` ) **Wins!**\n\n{}",
    "resigned": "**{STR} The 4-In-A-Row Game Is Ended!**\n\n**֍ Player** ( {} ) **Resigned!**\n**֍ Winner:** ( {} - `{}` )\n\n{}",
    "drawgame": "**{STR} The 4-In-A-Row Game Is Ended!**\n\n**֍ Its A Draw!**\n\n{}",
    "turngame": "`{STR} Next Move . . .`\n\n**{STR} Its** ( {} - `{}` ) **Turn!**\n**{STR} Moves:** `{}`\n\n{}",
}

EMPTY = "⚪"
KEY = "4IROW_GAMES"
MAX_AGE = 6 * 3600


def mention(user_id):
    return f"[{user_id}](tg://user?id={user_id})"


def load_games(event):
    games = client.DB.get_key(KEY) or {}
    limit = time.time() - MAX_AGE
    return {key: game for key, game in games.items() if game.get("created", time.time()) >= limit}


def save_games(event, games):
    client.DB.set_key(KEY, games)


def create_empty_board(rows, cols):
    return [[EMPTY for _ in range(cols)] for _ in range(rows)]


def display_board(board, marks=None, last=None):
    """Text board. `marks` are winning cells (replaced by a star), `last` is the last drop."""
    rows, cols = len(board), len(board[0])
    lines = []
    for row in range(rows):
        cells = []
        for col in range(cols):
            cell = board[row][col]
            if marks and (row, col) in marks:
                cell = "⭐"
            elif last and (row, col) == tuple(last):
                cell = "🟣" if cell == "🔵" else "🟠" if cell == "🔴" else cell
            cells.append(cell)
        lines.append("".join(cells))
    footer = "".join(str(col + 1) + "\u20e3" if col < 9 else "🔟" for col in range(cols))
    return "\n".join(lines + [footer])


def create_board_buttons(game_id, cols):
    buttons = []
    for col in range(cols):
        sname = str(client.functions.create_font((col + 1), 3))
        buttons.append(Button.inline(sname, f"Drop4inarow:{game_id}:{col}"))
    return [buttons, [Button.inline("🏳️ Resign", f"Resign4inarow:{game_id}")]]


def find_win(board, piece, need=4):
    """The winning cells for `piece`, or None."""
    rows, cols = len(board), len(board[0])
    for row in range(rows):
        for col in range(cols):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (-1, 1)):
                cells = [(row + dr * i, col + dc * i) for i in range(need)]
                if all(0 <= r < rows and 0 <= c < cols and board[r][c] == piece for r, c in cells):
                    return cells
    return None


def check_winner(board, piece, need=4):
    return find_win(board, piece, need) is not None


@client.Command(command="GM4inARow")
async def get4inarowgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "4inarowGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="4inarowGAME")
async def inpine4inarow(event):
    game_id = secrets.token_hex(nbytes=5)
    games = load_games(event)
    games[game_id] = LOBBY.new(event, {"board": None, "turn": None, "moves": 0})
    save_games(event, games)
    await event.answer([LOBBY.article(event, game_id, games[game_id], "TNTSelf - 4 In A Row Game 🎮")])


async def start4inarow(event, games, game_id, game):
    rows, cols = int(game["settings"]["rows"]), int(game["settings"]["cols"])
    game["board"] = create_empty_board(rows, cols)
    game["turn"] = first_player(game)
    game["players"] = {str(game["player1"]): "🔵", str(game["player2"]): "🔴"}
    save_games(event, games)
    text = client.getstrings(STRINGS)["startgame"].format(mention(game["player1"]), mention(game["player2"]), mention(game["turn"]),
                                                          game["players"][str(game["turn"])], display_board(game["board"]))
    text += f"\n\n**{client.STR} Connect:** `{game['settings']['connect']}`"
    await event.edit(text=text, buttons=create_board_buttons(game_id, cols))


LOBBY = Lobby("FourRow", "4-In-A-Row", "🎮", [
    ("rows", "Rows", [8, 4, 5, 6, 7, 9, 10]),
    ("cols", "Columns", [8, 4, 5, 6, 7]),
    ("connect", "Connect", [4, 3, 5]),
    FIRST_MOVE,
], lambda: load_games(None), lambda games: save_games(None, games), start4inarow)


@client.Callback(data=r"Drop4inarow\:(.*)\:(.*)", onlysubs=False)
async def drop4inarow(event):
    game_id = event.data_match.group(1).decode("utf-8")
    col = int(event.data_match.group(2).decode("utf-8"))
    games = load_games(event)
    if game_id not in games:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    game = games[game_id]
    player_id = str(event.sender_id)
    if player_id not in game.get("players", {}):
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    if player_id != str(game["turn"]):
        return await event.answer(client.getstrings(STRINGS)["notturn"], alert=True)
    rows, cols = len(game["board"]), len(game["board"][0])
    need = int(game["settings"]["connect"])
    if not 0 <= col < cols:
        return await event.answer(client.getstrings(STRINGS)["fullcol"], alert=True)
    for row in range(rows - 1, -1, -1):
        if game["board"][row][col] != EMPTY:
            continue
        piece = game["players"][player_id]
        game["board"][row][col] = piece
        game["moves"] += 1
        win = find_win(game["board"], piece, need)
        if win:
            games.pop(game_id, None)
            save_games(event, games)
            text = client.getstrings(STRINGS)["wingame"].format(mention(event.sender_id), piece, display_board(game["board"], marks=win))
            text += economy.duel(game, event.sender_id, "4-In-A-Row")
            return await event.edit(text=text, buttons=None)
        if game["moves"] == rows * cols:
            games.pop(game_id, None)
            save_games(event, games)
            return await event.edit(client.getstrings(STRINGS)["drawgame"].format(display_board(game["board"])) + economy.draw(game, "4-In-A-Row"), buttons=None)
        game["turn"] = game["player2"] if str(game["turn"]) == str(game["player1"]) else game["player1"]
        save_games(event, games)
        text = client.getstrings(STRINGS)["turngame"].format(mention(game["turn"]), game["players"][str(game["turn"])], game["moves"],
                                                             display_board(game["board"], last=(row, col)))
        return await event.edit(text=text, buttons=create_board_buttons(game_id, cols))
    await event.answer(client.getstrings(STRINGS)["fullcol"], alert=True)


@client.Callback(data=r"Resign4inarow\:(.*)", onlysubs=False)
async def resign4inarow(event):
    game_id = event.data_match.group(1).decode("utf-8")
    games = load_games(event)
    game = games.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    player_id = str(event.sender_id)
    if player_id not in game.get("players", {}):
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    winner = game["player2"] if player_id == str(game["player1"]) else game["player1"]
    games.pop(game_id, None)
    save_games(event, games)
    text = client.getstrings(STRINGS)["resigned"].format(mention(event.sender_id), mention(winner), game["players"][str(winner)],
                                                         display_board(game["board"]))
    await event.edit(text=text + economy.duel(game, winner, "4-In-A-Row"), buttons=None)
