from TNTSelf import client
from telethon import events, Button
import uuid
import random

__INFO__ = {
    "Category": "Games",
    "Name": "TicTacToe",
    "Info": {
        "Help": "To Create Tic-Tac-Toe Game And Play With Friends!",
        "Commands": {
            "{CMD}Gtictoe": {
                "Help": "To Play Tic-Tac-Toe Game",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "start_game": "**🎮 New Tic-Tac-Toe Game Started!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "already_registered": "❌ Game Is Full, Players Already Joined!",
    "cant_play_against_self": "❌ You Cannot Play Against Yourself!",
    "game_started": "**🎮 Tic-Tac-Toe Game Started!**\n\n**Players:**\n\n`{}` : ( `❌` )\n`{}` : ( `⭕` )\n\n**{STR} It's** `{}`'s **Turn!**\n\n{}",
    "game_not_found": "**{STR} The Game Has Ended Or Not Found!**",
    "not_your_turn": "❌ It's Not Your Turn!",
    "invalid_move": "❌ This Cell Is Already Taken!",
    "win_message": "**{STR} Game Over!**\n\n🎉 **Player** `{}` **Wins!**\n\n{}",
    "draw_message": "**{STR} Game Over!**\n\n⚖️ **It's A Draw!**\n\n{}",
    "turn_message": "**{STR} Next Turn...**\n\n**{STR} It's** `{}`'s **Turn!**\n\n{}",
}

GAMES = {}
ROWS, COLS = 3, 3

@client.Command(command="Gtictoe")
async def start_tic_tac_toe(event):
    await event.edit(client.STRINGS["wait"])
    chatid = event.chat_id
    res = await event.client.inline_query(client.bot.me.username, "tictoeGAME")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="tictoeGAME")
async def inline_tic_tac_toe(event):
    game_id = str(uuid.uuid4())
    GAMES[game_id] = {
        "player1": event.sender_id,
        "player2": None,
        "board": create_empty_board(),
        "turn": None,
        "moves": 0
    }
    text = client.getstrings(STRINGS)["start_game"]
    buttons = [[Button.inline("• Join Game •", f"JoinTicToe:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Tic-Tac-Toe 🎮", text=text, buttons=buttons)])

def create_empty_board():
    return [[" " for _ in range(COLS)] for _ in range(ROWS)]

def display_board(board):
    return "\n".join("|" + "|".join(row) + "|" for row in board)

def create_board_buttons(game_id):
    buttons = []
    for row in range(ROWS):
        row_buttons = []
        for col in range(COLS):
            symbol = GAMES[game_id]["board"][row][col]
            button_text = symbol if symbol != " " else "⬜"
            row_buttons.append(Button.inline(button_text, f"MoveTicToe:{game_id}:{row}:{col}"))
        buttons.append(row_buttons)
    return buttons

def check_winner(board, symbol):
    for row in range(ROWS):
        if all(board[row][col] == symbol for col in range(COLS)):
            return True
    for col in range(COLS):
        if all(board[row][col] == symbol for row in range(ROWS)):
            return True
    if all(board[i][i] == symbol for i in range(ROWS)):
        return True
    if all(board[i][COLS - 1 - i] == symbol for i in range(ROWS)):
        return True
    return False

@client.Callback(data=r"JoinTicToe:(.*?)", onlysubs=False)
async def join_tic_tac_toe(event):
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
        text = client.getstrings(STRINGS)["game_started"].format(GAMES[game_id]["player1"], GAMES[game_id]["player2"], turnplayer, display_board(GAMES[game_id]["board"]))
        buttons = create_board_buttons(game_id)
        await event.edit(text=text, buttons=buttons)
    else:
        await event.answer(client.getstrings(STRINGS)["already_registered"])

@client.Callback(data=r"MoveTicToe:(.*?):(\d+):(\d+)", onlysubs=False)
async def tic_tac_toe_move(event):
    data = event.data.decode("utf-8").split(":")
    game_id, row, col = data[1], int(data[2]), int(data[3])

    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    
    game = GAMES[game_id]
    player_id = event.sender_id

    if player_id != game["turn"]:
        return await event.answer(client.getstrings(STRINGS)["not_your_turn"], alert=True)
    
    if game["board"][row][col] != " ":
        return await event.answer(client.getstrings(STRINGS)["invalid_move"], alert=True)

    symbol = game["players"][player_id]
    game["board"][row][col] = symbol
    game["moves"] += 1

    if check_winner(game["board"], symbol):
        text = client.getstrings(STRINGS)["win_message"].format(player_id, display_board(game["board"]))
        await event.edit(text=text)
        del GAMES[game_id]
        return

    if game["moves"] == ROWS * COLS:
        await event.edit(client.getstrings(STRINGS)["draw_message"].format(display_board(game["board"])))
        del GAMES[game_id]
        return

    game["turn"] = game["player2"] if game["turn"] == game["player1"] else game["player1"]
    text = client.getstrings(STRINGS)["turn_message"].format(game["turn"], display_board(game["board"]))
    await event.edit(text=text, buttons=create_board_buttons(game_id))