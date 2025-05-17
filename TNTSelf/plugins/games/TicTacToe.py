from TNTSelf import client
from telethon import events, Button
import uuid
import random

INFO = {
    "Category": "Games",
    "Name": "TicTacToe",
    "Info": {
        "Help": "To Create Tic-Tac-Toe Game And Play With Friends!",
        "Commands": {
            "{CMD}GTicTacToe": {
                "Help": "To Play Tic-Tac-Toe Game",
            },
        },
    },
}
client.functions.AddInfo(INFO)

STRINGS = {
    "start_game": "**🎮 New Tic-Tac-Toe Game Started!**\n\n**{STR} Click The Button Below To Join To Game:**",
    "already_registered": "❌ Game Is Full, Players Already Joined To Game!",
    "cant_play_against_self": "❌ You Cannot Play Against Yourself!",
    "game_started": "**🎮 New Tic-Tac-Toe Game Started!**\n\n**{STR} Players:**\n\n`{}` : ( ❌ )\n`{}` : ( ⭕ )\n\n**{STR} Its** ( {} - {} ) **Turn!**",
    "game_not_found": "**{STR} The Game Is Already Ended Or Not Found!**",
    "not_your_turn": "❌ Its Not Your Turn!",
    "cell_taken": "❌ This Cell Is Already Taken!",
    "win_message": "**{STR} Game Is Ended!**\n\n**🎉 Player** ( `{}` - `{}` ) **Wins!**",
    "draw_message": "**{STR} Game Is Ended!**\n\n**⚖️ Its A Draw!**",
    "turn_message": "`{STR} Next . . .`\n\n**{STR} Its** ( `{}` - `{}` ) **Turn!**",
    "notmove": "{STR} The Game Is Ended Or Not Found!",
}

SIZE = 3
GAMES = {}

@client.Command(command="GTicTacToe")
async def get_tictactoe_game(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "TicTacToeGAME")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="TicTacToeGAME")
async def inline_tictactoe(event):
    game_id = str(uuid.uuid4())
    GAMES[game_id] = {
        "player1": event.sender_id,
        "player2": None,
        "board": [[" " for _ in range(SIZE)] for _ in range(SIZE)],
        "turn": None,
        "moves": 0
    }
    text = client.getstrings(STRINGS)["start_game"]
    buttons = [[Button.inline("• Join Game •", f"JoinTicTacToe:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Tic Tac Toe Game 🎮", text=text, buttons=buttons)])

def create_board_buttons(game_id, complete=False):
    buttons = []
    game = GAMES[game_id]
    for row in range(SIZE):
        line = []
        for col in range(SIZE):
            cell = game["board"][row][col]
            if complete:
                line.append(Button.inline(cell, "NotMove"))
            elif cell == " ":
                line.append(Button.inline(" ", f"MoveTicTacToe:{game_id}:{row}:{col}"))
            else:
                line.append(Button.inline(cell, "NotMove"))
        buttons.append(line)
    return buttons

def check_winner(board, piece):
    for row in board:
        if all(cell == piece for cell in row):
            return True
    for col in range(SIZE):
        if all(board[row][col] == piece for row in range(SIZE)):
            return True
    if all(board[i][i] == piece for i in range(SIZE)) or all(board[i][SIZE - i - 1] == piece for i in range(SIZE)):
        return True
    return False

@client.Callback(data=r"JoinTicTacToe:(.*?)", onlysubs=False)
async def join_tictactoe_game(event):
    game_id = event.data.decode("utf-8").split(":")[1]
    user_id = event.sender_id
    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    if GAMES[game_id]["player2"] is None:
        if user_id == GAMES[game_id]["player1"]:
            return await event.answer(client.getstrings(STRINGS)["cant_play_against_self"], alert=True)
        await event.edit(client.STRINGS["wait"])
        GAMES[game_id]["player2"] = user_id
        turnplayer = random.choice([GAMES[game_id]["player1"], GAMES[game_id]["player2"]])
        GAMES[game_id]["turn"] = turnplayer
        GAMES[game_id]["players"] = {GAMES[game_id]["player1"]: "❌", GAMES[game_id]["player2"]: "⭕"}
        text = client.getstrings(STRINGS)["game_started"].format(GAMES[game_id]["player1"], GAMES[game_id]["player2"], turnplayer, GAMES[game_id]["players"][turnplayer])
        buttons = create_board_buttons(game_id)
        await event.edit(text=text, buttons=buttons)
    else:
        await event.answer(client.getstrings(STRINGS)["already_registered"])

@client.Callback(data=r"MoveTicTacToe:(.*?):(\d+):(\d+)", onlysubs=False)
async def move_tictactoe(event):
    data = event.data.decode("utf-8").split(":")
    game_id, row, col = data[1], int(data[2]), int(data[3])
    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    game = GAMES[game_id]
    player_id = event.sender_id
    if player_id != game["turn"]:
        return await event.answer(client.getstrings(STRINGS)["not_your_turn"], alert=True)
    if game["board"][row][col] != " ":
        return await event.answer(client.getstrings(STRINGS)["cell_taken"], alert=True)
    player_symbol = game["players"][player_id]
    game["board"][row][col] = player_symbol
    game["moves"] += 1
    if check_winner(game["board"], player_symbol):
        text = client.getstrings(STRINGS)["win_message"].format(player_id, player_symbol)
        buttons = create_board_buttons(game_id, complete=True)
        await event.edit(text=text, buttons=buttons)
        del GAMES[game_id]
        return
    if game["moves"] == SIZE * SIZE:
        await event.edit(client.getstrings(STRINGS)["draw_message"])
        del GAMES[game_id]
        return
    game["turn"] = game["player2"] if game["turn"] == game["player1"] else game["player1"]
    text = client.getstrings(STRINGS)["turn_message"].format(player_id, game["players"][game["turn"]])
    buttons = create_board_buttons(game_id)
    await event.edit(text=text, buttons=buttons)

@client.Callback(data="NotMove")
async def notmovetic(event):
    text = client.getstrings(STRINGS)["notmove"]
    await event.answer(text, alert=True)