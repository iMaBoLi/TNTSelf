from TNTSelf import client
from telethon import events, Button
import secrets
import random

INFO = {
    "Category": "Games",
    "Name": "Doz",
    "Info": {
        "Help": "To Create Doz Game And Play With Friends!",
        "Commands": {
            "{CMD}GMDoz": {
                "Help": "To Play Doz Game",
            },
        },
    },
}
client.functions.AddInfo(INFO)

STRINGS = {
    "creategame": "**🎮 The New Doz Game Is Created!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "playself": "🚫 You Cannot Play Against With Yourself!",
    "startgame": "**🎮 The New Doz Game Is Started!**\n\n**{STR} Players:**\n\n`{}` : ( ❌ )\n`{}` : ( ⭕ )\n\n**{STR} Its** ( {} - {} ) **Turn!**",
    "notgame": "**{STR} The Game Is Already Ended Or Not Found!**",
    "notturn": "🚫 Its Not Your Turn!",
    "notcell": "🚫 This Cell Is Already Taken!",
    "wingame": "**{STR} The Doz Game Is Ended!**\n\n**🎉 Player** ( `{}` - `{}` ) **Wins!**",
    "drawgame": "**{STR} The Doz Game Is Ended!**\n\n**⚖️ Its A Draw!**",
    "turngame": "`{STR} Next Move . . .`\n\n**{STR} Its** ( `{}` - `{}` ) **Turn!**",
    "fillcell": "{STR} This Cell Is Already Filled!",
    "notmove": "{STR} The Game Is Ended Or Not Found!",
}

SIZE = 3

def create_board_buttons(event, game_id, complete=False):
    buttons = []
    GAMES = event.client.user.DB.get_key("DOZ_GAMES") or {}
    game = GAMES[game_id]
    for row in range(SIZE):
        line = []
        for col in range(SIZE):
            cell = game["board"][row][col]
            if complete:
                line.append(Button.inline(cell, "NotMove"))
            elif cell == " ":
                line.append(Button.inline(" ", f"MoveDozGame:{game_id}:{row}:{col}"))
            else:
                line.append(Button.inline(cell, "FillCell"))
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

@client.Command(command="GMDoz")
async def dozgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "DozGAME")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="DozGAME")
async def inpinedozgame(event):
    game_id = secrets.token_hex(nbytes=5)
    GAMES = event.client.user.DB.get_key("DOZ_GAMES") or {}
    GAMES[game_id] = {
        "player1": event.sender_id,
        "player2": None,
        "board": [[" " for _ in range(SIZE)] for _ in range(SIZE)],
        "turn": None,
        "moves": 0
    }
    event.client.user.DB.set_key("DOZ_GAMES", GAMES)
    text = client.getstrings(STRINGS)["creategame"]
    buttons = [[Button.inline("• Join Game •", f"JoinDozGame:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Doz Game 🎮", text=text, buttons=buttons)])

@client.Callback(data=r"JoinDozGame\:(.*)", onlysubs=False)
async def joindozgame(event):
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
    GAMES[game_id]["players"] = {GAMES[game_id]["player1"]: "❌", GAMES[game_id]["player2"]: "⭕"}
    event.client.user.DB.set_key("DOZ_GAMES", GAMES)
    text = client.getstrings(STRINGS)["startgame"].format(GAMES[game_id]["player1"], GAMES[game_id]["player2"], turnplayer, GAMES[game_id]["players"][turnplayer])
    buttons = create_board_buttons(event, game_id)
    await event.edit(text=text, buttons=buttons)

@client.Callback(data=r"MoveDozGame\:(.*)\:(.*)\:(.*)", onlysubs=False)
async def movedozgame(event):
    game_id = event.data_match.group(1).decode('utf-8')
    row = int(event.data_match.group(2).decode('utf-8'))
    col = int(event.data_match.group(3).decode('utf-8'))
    GAMES = event.client.user.DB.get_key("DOZ_GAMES") or {}
    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["notgame"])
    game = GAMES[game_id]
    player_id = str(event.sender_id)
    if player_id != str(game["turn"]):
        return await event.answer(client.getstrings(STRINGS)["notturn"], alert=True)
    if game["board"][row][col] != " ":
        return await event.answer(client.getstrings(STRINGS)["notcell"], alert=True)
    player_symbol = game["players"][player_id]
    game["board"][row][col] = player_symbol
    game["moves"] += 1
    GAMES[game_id] = game
    event.client.user.DB.set_key("DOZ_GAMES", GAMES)
    if check_winner(game["board"], player_symbol):
        text = client.getstrings(STRINGS)["wingame"].format(player_id, player_symbol)
        buttons = create_board_buttons(event, game_id, complete=True)
        await event.edit(text=text, buttons=buttons)
        del GAMES[game_id]
        event.client.user.DB.set_key("DOZ_GAMES", GAMES)
        return
    if game["moves"] == SIZE * SIZE:
        await event.edit(client.getstrings(STRINGS)["drawgame"])
        del GAMES[game_id]
        event.client.user.DB.set_key("DOZ_GAMES", GAMES)
        return
    game["turn"] = game["player2"] if game["turn"] == game["player1"] else game["player1"]
    GAMES[game_id] = game
    event.client.user.DB.set_key("DOZ_GAMES", GAMES)
    text = client.getstrings(STRINGS)["turngame"].format(player_id, game["players"][str(game["turn"])])
    buttons = create_board_buttons(event, game_id)
    await event.edit(text=text, buttons=buttons)

@client.Callback(data="FillCell", onlysubs=False)
async def fillcelldoz(event):
    text = client.getstrings(STRINGS)["fillcell"]
    await event.answer(text, alert=True)

@client.Callback(data="NotMove", onlysubs=False)
async def notmovedoz(event):
    text = client.getstrings(STRINGS)["notmove"]
    await event.answer(text, alert=True)
