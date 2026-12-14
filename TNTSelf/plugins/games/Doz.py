from TNTSelf import client
from telethon import Button
import random
import secrets
import time

__NAME__ = "Doz"
__INFO__ = {
    "Help": "To Create Doz Game And Play With Friends!",
    "Commands": {
        "{CMD}GMDoz": {
            "Help": "To Play Doz Game",
            "Note": "Tic-tac-toe for two players. The first mover is random, the winning line is highlighted, and either player can resign."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "creategame": "**🎮 The New Doz Game Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "startgame": "**🎮 The New Doz Game Is Started!**\n\n**{STR} Players:**\n\n{} : ( ❌ )\n{} : ( ⭕ )\n\n**{STR} Its** ( {} - {} ) **Turn!**",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notturn": "🚫 Its Not Your Turn!",
    "notplayer": "🚫 You Are Not Playing In This Game!",
    "notcell": "🚫 This Cell Is Already Taken!",
    "wingame": "**{STR} The Doz Game Is Ended!**\n\n**🎉 Player** ( {} - `{}` ) **Wins!**",
    "resigned": "**{STR} The Doz Game Is Ended!**\n\n**🏳️ Player** ( {} ) **Resigned!**\n**🎉 Winner:** ( {} - `{}` )",
    "drawgame": "**{STR} The Doz Game Is Ended!**\n\n**⚖️ Its A Draw!**",
    "turngame": "`{STR} Next Move . . .`\n\n**{STR} Its** ( {} - `{}` ) **Turn!**\n**{STR} Moves:** `{}`",
    "fillcell": "{STR} This Cell Is Already Filled!",
    "notmove": "{STR} The Game Is Ended Or Not Found!",
}

SIZE = 3
KEY = "DOZ_GAMES"
MAX_AGE = 6 * 3600


def mention(user_id):
    return f"[{user_id}](tg://user?id={user_id})"


def load_games(event):
    games = event.client.user.DB.get_key(KEY) or {}
    limit = time.time() - MAX_AGE
    return {key: game for key, game in games.items() if game.get("created", time.time()) >= limit}


def save_games(event, games):
    event.client.user.DB.set_key(KEY, games)


def winning_line(board, piece):
    """Cells of the first winning line for `piece`, or None."""
    lines = [[(row, col) for col in range(SIZE)] for row in range(SIZE)]
    lines += [[(row, col) for row in range(SIZE)] for col in range(SIZE)]
    lines += [[(i, i) for i in range(SIZE)], [(i, SIZE - i - 1) for i in range(SIZE)]]
    for line in lines:
        if all(board[row][col] == piece for row, col in line):
            return line
    return None


def check_winner(board, piece):
    return winning_line(board, piece) is not None


def create_board_buttons(event, game_id, complete=False, line=None):
    games = load_games(event)
    game = games[game_id]
    buttons = []
    for row in range(SIZE):
        cells = []
        for col in range(SIZE):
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
    games[game_id] = {"player1": event.sender_id, "player2": None, "board": [[" "] * SIZE for _ in range(SIZE)],
                      "turn": None, "moves": 0, "created": time.time()}
    save_games(event, games)
    text = client.getstrings(STRINGS)["creategame"]
    buttons = [[Button.inline("• Join Game •", f"JoinDozGame:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Doz Game 🎮", text=text, buttons=buttons)])


@client.Callback(data=r"JoinDozGame\:(.*)", onlysubs=False)
async def joindozgame(event):
    game_id = event.data_match.group(1).decode("utf-8")
    user_id = event.sender_id
    games = load_games(event)
    if game_id not in games:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    game = games[game_id]
    if game["player2"] is not None:
        return await event.answer(client.getstrings(STRINGS)["notplayer"], alert=True)
    if user_id == game["player1"]:
        return await event.answer(client.getstrings(STRINGS)["playself"], alert=True)
    game["player2"] = user_id
    game["turn"] = random.choice([game["player1"], game["player2"]])
    game["players"] = {str(game["player1"]): "❌", str(game["player2"]): "⭕"}
    save_games(event, games)
    text = client.getstrings(STRINGS)["startgame"].format(mention(game["player1"]), mention(game["player2"]),
                                                          mention(game["turn"]), game["players"][str(game["turn"])])
    await event.edit(text=text, buttons=create_board_buttons(event, game_id))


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
    if not (0 <= row < SIZE and 0 <= col < SIZE) or game["board"][row][col] != " ":
        return await event.answer(client.getstrings(STRINGS)["notcell"], alert=True)
    symbol = game["players"][player_id]
    game["board"][row][col] = symbol
    game["moves"] += 1
    line = winning_line(game["board"], symbol)
    if line:
        save_games(event, games)
        text = client.getstrings(STRINGS)["wingame"].format(mention(event.sender_id), symbol)
        buttons = create_board_buttons(event, game_id, complete=True, line=line)
        games.pop(game_id, None)
        save_games(event, games)
        return await event.edit(text=text, buttons=buttons)
    if game["moves"] == SIZE * SIZE:
        save_games(event, games)
        buttons = create_board_buttons(event, game_id, complete=True)
        games.pop(game_id, None)
        save_games(event, games)
        return await event.edit(client.getstrings(STRINGS)["drawgame"], buttons=buttons)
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
    await event.edit(text=text, buttons=buttons)


@client.Callback(data="FillCell", onlysubs=False)
async def fillcelldoz(event):
    await event.answer(client.getstrings(STRINGS)["fillcell"], alert=True)


@client.Callback(data="NotMove", onlysubs=False)
async def notmovedoz(event):
    await event.answer(client.getstrings(STRINGS)["notmove"], alert=True)
