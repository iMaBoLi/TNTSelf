from TNTSelf import client
from telethon import events, Button
import uuid
import random

__INFO__ = {
    "Category": "Games",
    "Name": "4inARow",
    "Info": {
        "Help": "To Create 4-In-A-Row Game And Play With Friends!",
        "Commands": {
            "{CMD}G4inarow": {
                "Help": "To Play 4-In-A-Row Game",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "start_game": "**🎮 New 4-in-a-Row Game Started!**\n\n**{STR} Click The Button Below To Join To Game:**",
    "already_registered": "❌ Game Is Full, Players Already Joined To Game!",
    "cant_play_against_self": "❌ You Cannot Play Against Yourself!",
    "game_started": "**🎮 New 4-in-a-Row Game Started!**\n\n**{STR} Players:**\n\n`{}` : ( `🔵` )\n`{}` : ( `🔴` )\n\n**{STR} Its** ( `{}` - `{}` ) **Turn!**\n\n`{}`",
    "game_not_found": "**{STR} The Game Is Already Ended Or Not Found!**",
    "not_your_turn": "❌ Its Not Your Turn!",
    "column_full": "❌ This Column Is Full!",
    "win_message": "**{STR} Game Is Ended!**\n\n**🎉 Player** ( `{}` - `{}` ) **Wins!**\n\n`{}`",
    "draw_message": "**{STR} Game Is Ended!**\n\n**⚖️ Its A Draw!**\n\n`{}`",
    "turn_message": "`{STR} Next . . .`\n\n**{STR} Its** ( `{}` - `{}` ) **Turn!**\n\n`{}`",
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
    jtext = "• Join Game •"
    buttons = [[Button.inline(jtext, f"Join4inarow:{game_id}")]]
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
        await event.edit(client.STRINGS["wait"])
        GAMES[game_id]["player2"] = user_id
        turnplayer = random.choice([GAMES[game_id]["player1"], GAMES[game_id]["player2"]])
        GAMES[game_id]["turn"] = turnplayer
        GAMES[game_id]["players"] = {GAMES[game_id]["player1"]: "🔵", GAMES[game_id]["player2"]: "🔴"}
        text = client.getstrings(STRINGS)["game_started"].format(GAMES[game_id]["player1"], GAMES[game_id]["player2"], turnplayer, GAMES[game_id]["players"][turnplayer], display_board(GAMES[game_id]["board"]))
        buttons = create_board_buttons(game_id)
        await event.edit(text=text ,buttons=buttons)
    else:
        await event.answer(client.getstrings(STRINGS)["already_registered"])

@client.Callback(data=r"Drop4inarow:(.*?):(\d+)", onlysubs=False)
async def drop4inarow(event):
    data = event.data.decode("utf-8")
    game_id, col = data.split(":")[1], int(data.split(":")[2])
    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    game = GAMES[game_id]
    player_id = event.sender_id
    if player_id != game["turn"]:
        return await event.answer(client.getstrings(STRINGS)["not_your_turn"], alert=True)
    for row in range(ROWS - 1, -1, -1):
        if game["board"][row][col] == " ⚪ ":
            playerid = " " + game["players"][player_id] + " "
            game["board"][row][col] = playerid
            game["moves"] += 1
            if check_winner(game["board"], playerid):
                text = client.getstrings(STRINGS)["win_message"].format(player_id, game["players"][player_id], board=display_board(game["board"]))
                await event.edit(text=text)
                del GAMES[game_id]
                return
            if game["moves"] == ROWS * COLS:
                await event.edit(client.getstrings(STRINGS)["draw_message"].format(board=display_board(game["board"])))
                del GAMES[game_id]
                return
            game["turn"] = game["player2"] if game["turn"] == game["player1"] else game["player1"]
            text = client.getstrings(STRINGS)["turn_message"].format(player_id, game["players"][game["turn"]], board=display_board(game["board"]))
            await event.edit(text=text, buttons=create_board_buttons(game_id))
            return
    await event.answer(client.getstrings(STRINGS)["column_full"], alert=True)