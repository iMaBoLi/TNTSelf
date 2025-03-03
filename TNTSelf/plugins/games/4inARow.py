from TNTSelf import client
from telethon import events, Button
import uuid
import random

__INFO__ = {
    "Category": "Games",
    "Name": "4inARow",
    "Info": {
        "Help": "To Create Image For Your Prompt White Beautiful Styles!",
        "Commands": {
            "{CMD}SStyle <Style-Name>": {
                "Help": "To Set Style Model",
            },
            "{CMD}GenPhoto <Prompt>": {
                "Help": "To Generating Photo",
                "Input": {
                    "<Prompt>": "Your Prompt For Generate Photo",
                },
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "start_game": "🎮 4-in-a-Row started!\nClick the button below to join as Player 2:",
    "join_button": "Join as Player 2",
    "already_registered": "❌ Player 2 has already joined.",
    "cant_play_against_self": "❌ You cannot play against yourself!",
    "game_not_found": "❌ Game not found.",
    "not_your_turn": "❌ Its not your turn!",
    "column_full": "❌ This column is full!",
    "win_message": "🎉 {player} ({piece}) wins!\n{board}",
    "draw_message": "⚖️ Its a draw!\n{board}",
    "turn_message": "🎲 Its {player}s ({piece}) turn.\n{board}",
    "game_started": "🎮 4-in-a-Row started!\n🔵 Player 1: {player1}\n🔴 Player 2: {player2}\n🎲 {turn}s turn.\n{board}",
    "joined_p1": "✅ You joined as Player 1! Waiting for Player 2...",
    "joined_p2": "✅ You joined as Player 2! Game starting...",
    "game_ended": "🎮 Game ended.",
    "new_game_text": "🎲 Click to start a new 4-in-a-Row game!"
}

ROWS = 8
COLS = 8
GAMES = {}

@client.Command(command="G4inARow")
async def get4inarowgame(event):
    await event.edit(client.STRINGS["wait"])
    chatid = event.chat_id
    res = await event.client.inline_query(client.bot.me.username, "4inarowGAME")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="4inarowGAME")
async def inpine4inarow(event):
    game_id = str(uuid.uuid4())  
    GAMES[game_id] = {
        "player1": event.sender_id,
        "player2": None,
        "board": create_empty_board(),
        "turn": None,
        "moves": 0
    }
    text = client.getstrings(STRINGS)["start_game"]
    buttons = [[Button.inline(client.getstrings(STRINGS)["join_button"], f"Join4inarow:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - 4 In A Row Game 🎮", text=text, buttons=buttons)])

def create_empty_board():
    return [[" ⚪ " for _ in range(COLS)] for _ in range(ROWS)]

def display_board(board):
    return "\n".join("|" + "|".join(row) + "|" for row in board)

def create_board_buttons(game_id):
    buttons = []
    for col in range(COLS):
        sname = str(client.functions.create_font((col + 1), 3))
        buttons.append(Button.inline(sname, f"Drop4inarow:{game_id}:{col}"))
    return [buttons]
    
def check_winner(board, piece):
    for row in range(ROWS):
        for col in range(COLS - 3):
            if all(board[row][col + i] == piece for i in range(4)):
                return True
    for row in range(ROWS - 3):
        for col in range(COLS):
            if all(board[row + i][col] == piece for i in range(4)):
                return True
    for row in range(ROWS - 3):
        for col in range(COLS - 3):
            if all(board[row + i][col + i] == piece for i in range(4)):
                return True
    for row in range(3, ROWS):
        for col in range(COLS - 3):
            if all(board[row - i][col + i] == piece for i in range(4)):
                return True
    return False

@client.Callback(data=r"Join4inarow:(.*?)", onlysubs=False)
async def join4inarowgame(event):
    game_id = event.data.decode("utf-8").split(":")[1]
    user_id = event.sender_id
    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    if GAMES[game_id]["player2"] is None:
        if user_id == GAMES[game_id]["player1"]:
            return await event.answer(client.getstrings(STRINGS)["cant_play_against_self"], alert=True)
        GAMES[game_id]["player2"] = user_id
        turnplayer = random.choice([GAMES[game_id]["player1"], GAMES[game_id]["player2"]])
        GAMES[game_id]["turn"] = turnplayer
        GAMES[game_id]["players"] = {GAMES[game_id]["player1"]: "🔵", GAMES[game_id]["player2"]: "🔴"}
        text = client.getstrings(STRINGS)["game_started"].format(player1=GAMES[game_id]["player1"], player2=GAMES[game_id]["player2"], turn=GAMES[game_id]["players"][turnplayer], board=display_board(GAMES[game_id]["board"]))
        buttons = create_board_buttons(game_id)
        await event.edit(text=text ,buttons=buttons)
    else:
        await event.answer(client.getstrings(STRINGS)["already_registered"])

@client.Callback(data=r"Drop4inarow:(.*?):(\d+)", onlysubs=False)
async def drop4inarow(event):
    data = event.data.decode("utf-8")
    game_id, col = data.split(":")[1], int(data.split(":")[2])
    if game_id not in GAMES:
        return await event.answer(client.getstrings(STRINGS)["game_not_found"])
    game = GAMES[game_id]
    player_id = event.sender_id
    if player_id != game["turn"]:
        return await event.answer(client.getstrings(STRINGS)["not_your_turn"])
    for row in range(ROWS - 1, -1, -1):
        if game["board"][row][col] == " ⚪ ":
            game["board"][row][col] = " " + game["players"][player_id] + " "
            game["moves"] += 1
            if check_winner(game["board"], game["players"][player_id]):
                await event.edit(
                    client.getstrings(STRINGS)["win_message"].format(
                        player="Player 1" if player_id == game["player1"] else "Player 2",
                        piece=game["players"][player_id],
                        board=display_board(game["board"])
                    )
                )
                del GAMES[game_id]
                return
            if game["moves"] == ROWS * COLS:
                await event.edit(client.getstrings(STRINGS)["draw_message"].format(board=display_board(game["board"])))
                del GAMES[game_id]
                return
            game["turn"] = game["player2"] if game["turn"] == game["player1"] else game["player1"]
            await event.edit(
                client.getstrings(STRINGS)["turn_message"].format(
                    player="Player 1" if game["turn"] == game["player1"] else "Player 2",
                    piece=game["players"][game["turn"]],
                    board=display_board(game["board"])
                ),
                buttons=create_board_buttons(game_id)
            )
            return
    await event.answer(client.getstrings(STRINGS)["column_full"])