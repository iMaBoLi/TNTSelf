from TNTSelf import client
from telethon import events, Button
import secrets
import random

__INFO__ = {
    "Category": "Games",
    "Name": "4inARow",
    "Info": {
        "Help": "To Create 4-In-A-Row Game And Play With Friends!",
        "Commands": {
            "{CMD}GM4inARow": {
                "Help": "To Play 4-In-A-Row Game",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "creategame": "**🎮 The New 4-In-A-Row Game Is Created!**\n\n**{STR} Click The Button Below To Join To Game:**",
    "playself": "❌ You Cannot Play Against Yourself!",
    "startgame": "**🎮 The New 4-In-A-Row Game Is Started!**\n\n**{STR} Players:**\n\n`{}` : ( `🔵` )\n`{}` : ( `🔴` )\n\n**{STR} Its** ( `{}` - `{}` ) **Turn!**\n\n`{}`",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notturn": "❌ Its Not Your Turn!",
    "fullcol": "❌ This Column Is Full!",
    "wingame": "**{STR} The 4-In-A-Row Game Is Ended!**\n\n**🎉 Player** ( `{}` - `{}` ) **Wins!**\n\n`{}`",
    "drawgame": "**{STR} The 4-In-A-Row Game Is Ended!**\n\n**⚖️ Its A Draw!**\n\n`{}`",
    "turngame": "`{STR} Next Move . . .`\n\n**{STR} Its** ( `{}` - `{}` ) **Turn!**\n\n`{}`",
}

ROWS = 8
COLS = 8
GAMES = {}

@client.Command(command="GM4inARow")
async def get4inarowgame(event):
    await event.edit(client.STRINGS["wait"])
    chatid = event.chat_id
    res = await event.client.inline_query(client.bot.me.username, "4inarowGAME")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="4inarowGAME")
async def inpine4inarow(event):
    game_id = secrets.token_hex(nbytes=5)
    GAMES = event.client.user.DB.get_key("DOZ_GAMES") or {}
    GAMES[game_id] = {
        "player1": event.sender_id,
        "player2": None,
        "board": create_empty_board(),
        "turn": None,
        "moves": 0
    }
    event.client.user.DB.set_key("DOZ_GAMES", GAMES)
    text = client.getstrings(STRINGS)["creategame"]
    buttons = [[Button.inline("• Join Game •", f"Join4inarowGame:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - 4 In A Row Game 🎮", text=text, buttons=buttons)])

def create_empty_board():
    return [["⚪" for _ in range(COLS)] for _ in range(ROWS)]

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

@client.Callback(data=r"Join4inarowGame\:(.*)", onlysubs=False)
async def join4inarowgame(event):
    game_id = event.data_match.group(1).decode('utf-8')
    user_id = event.sender_id
    GAMES = event.client.user.DB.get_key("DOZ_GAMES") or {}
    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    if user_id == GAMES[game_id]["player1"]:
        return await event.answer(client.getstrings(STRINGS)["playself"], alert=True)
    await event.edit(client.STRINGS["wait"])
    GAMES[game_id]["player2"] = user_id
    turnplayer = random.choice([GAMES[game_id]["player1"], GAMES[game_id]["player2"]])
    GAMES[game_id]["turn"] = turnplayer
    GAMES[game_id]["players"] = {GAMES[game_id]["player1"]: "🔵", GAMES[game_id]["player2"]: "🔴"}
    event.client.user.DB.set_key("DOZ_GAMES", GAMES)
    text = client.getstrings(STRINGS)["startgame"].format(GAMES[game_id]["player1"], GAMES[game_id]["player2"], turnplayer, GAMES[game_id]["players"][turnplayer], display_board(GAMES[game_id]["board"]))
    buttons = create_board_buttons(game_id)
    await event.edit(text=text ,buttons=buttons)

@client.Callback(data=r"Drop4inarow\:(.*)\:(.*)", onlysubs=False)
async def drop4inarow(event):
    game_id = event.data_match.group(1).decode('utf-8')
    col = int(event.data_match.group(2).decode('utf-8'))
    GAMES = event.client.user.DB.get_key("DOZ_GAMES") or {}
    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    game = GAMES[game_id]
    player_id = str(event.sender_id)
    if player_id != str(game["turn"]):
        return await event.answer(client.getstrings(STRINGS)["notturn"], alert=True)
    for row in range(ROWS - 1, -1, -1):
        if game["board"][row][col] == "⚪":
            playerid = game["players"][player_id]
            game["board"][row][col] = playerid
            game["moves"] += 1
            GAMES[game_id] = game
            event.client.user.DB.set_key("DOZ_GAMES", GAMES)
            if check_winner(game["board"], playerid):
                text = client.getstrings(STRINGS)["wingame"].format(player_id, playerid, display_board(game["board"]))
                await event.edit(text=text)
                del GAMES[game_id]
                event.client.user.DB.set_key("DOZ_GAMES", GAMES)
                return
            if game["moves"] == ROWS * COLS:
                await event.edit(client.getstrings(STRINGS)["drawgame"].format(display_board(game["board"])))
                del GAMES[game_id]
                event.client.user.DB.set_key("DOZ_GAMES", GAMES)
                return
            game["turn"] = game["player2"] if game["turn"] == game["player1"] else game["player1"]
            GAMES[game_id] = game
            event.client.user.DB.set_key("DOZ_GAMES", GAMES)
            text = client.getstrings(STRINGS)["turngame"].format(player_id, game["players"][str(game["turn"])], display_board(game["board"]))
            await event.edit(text=text, buttons=create_board_buttons(game_id))
            return
    await event.answer(client.getstrings(STRINGS)["fullcol"], alert=True)