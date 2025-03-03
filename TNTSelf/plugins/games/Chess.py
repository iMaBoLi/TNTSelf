from TNTSelf import client
from telethon import events, Button
import chess
import uuid
import random

__INFO__ = {
    "Category": "Games",
    "Name": "Chess",
    "Info": {
        "Help": "To Create Chess Game And Play With Friends!",
        "Commands": {
            "{CMD}chess": {
                "Help": "To Play Chess Game",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "start_game": "**🎮 New Chess Game Started!**\n\n**{STR} Click Below To Join The Game:**",
    "already_registered": "❌ Game Is Full, Players Already Joined!",
    "cant_play_against_self": "❌ You Cannot Play Against Yourself!",
    "game_started": "**🎮 Chess Game Started!**\n\n**{STR} Players:**\n\n`{}` : ( `⚪` )\n`{}` : ( `⚫` )\n\n**{STR} It's** ( `{}` ) **Turn!**\n\n{}",
    "game_not_found": "**{STR} The Game Is Already Ended Or Not Found!**",
    "not_your_turn": "❌ It's Not Your Turn!",
    "invalid_selection": "❌ You Selected An Invalid Piece!",
    "invalid_move": "❌ This Move Is Not Allowed!",
    "win_message": "**{STR} Game Ended!**\n\n**🎉 Player** ( `{}` ) **Wins!**\n\n{}",
    "draw_message": "**{STR} Game Ended!**\n\n**⚖️ It's A Draw!**\n\n{}",
    "turn_message": "`{STR} Next . . .`\n\n**{STR} It's** ( `{}` ) **Turn!**\n\n{}",
    "selected_piece": "**{STR} Piece Selected:** `{}` at `{}`\n\n**Choose A Destination:**",
}

PIECE_SYMBOLS = {
    "p": "♟", "r": "♜", "n": "♞", "b": "♝", "q": "♛", "k": "♚",
    "P": "♙", "R": "♖", "N": "♘", "B": "♗", "Q": "♕", "K": "♔",
    ".": "▪"
}

GAMES = {}

@client.Command(command="chess")
async def start_chess(event):
    chat_id = event.chat_id
    game_id = str(uuid.uuid4())
    GAMES[game_id] = {
        "player1": event.sender_id,
        "player2": None,
        "board": chess.Board(),
        "turn": None,
        "selected": None,
    }
    text = client.getstrings(STRINGS)["start_game"]
    join_button = [[Button.inline("• Join Game •", f"JoinChess:{game_id}")]]
    await event.edit(text, buttons=join_button)

@client.Callback(data=r"JoinChess:(.*?)", onlysubs=False)
async def join_chess(event):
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

        text = client.getstrings(STRINGS)["game_started"].format(
            GAMES[game_id]["player1"], GAMES[game_id]["player2"], turnplayer, display_board(GAMES[game_id]["board"])
        )
        buttons = generate_board_buttons(GAMES[game_id]["board"], game_id)
        await event.edit(text, buttons=buttons)
    else:
        await event.answer(client.getstrings(STRINGS)["already_registered"])

def display_board(board):
    rows = str(board).split("\n")
    return "\n".join(["|".join(PIECE_SYMBOLS.get(ch, ch) for ch in row.split()) + "|" for row in rows])

def generate_board_buttons(board, game_id):
    buttons = []
    rows = str(board).split("\n")
    for i, row in enumerate(rows):
        buttons.append([Button.inline(PIECE_SYMBOLS.get(ch, ch), f"SelectChess:{game_id}:{chr(97+j)}{8-i}") for j, ch in enumerate(row.split())])
    return buttons

@client.Callback(data=r"SelectChess:(.*?):([a-h][1-8])", onlysubs=False)
async def select_chess_piece(event):
    data = event.data.decode("utf-8").split(":")
    game_id, pos = data[1], data[2]

    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])

    game = GAMES[game_id]
    player_id = event.sender_id
    board = game["board"]

    if player_id != game["turn"]:
        return await event.answer(client.getstrings(STRINGS)["not_your_turn"], alert=True)

    square = chess.parse_square(pos)
    piece = board.piece_at(square)

    if not piece or (piece.color and player_id != game["player1"]) or (not piece.color and player_id != game["player2"]):
        return await event.answer(client.getstrings(STRINGS)["invalid_selection"], alert=True)

    game["selected"] = pos
    possible_moves = [move.uci()[2:4] for move in board.legal_moves if move.uci().startswith(pos)]
    buttons = [[Button.inline(PIECE_SYMBOLS["."], f"MoveChess:{game_id}:{pos}:{dest}")] for dest in possible_moves]

    await event.edit(client.getstrings(STRINGS)["selected_piece"].format(PIECE_SYMBOLS[str(piece)], pos), buttons=buttons)

@client.Callback(data=r"MoveChess:(.*?):([a-h][1-8]):([a-h][1-8])", onlysubs=False)
async def move_chess_piece(event):
    data = event.data.decode("utf-8").split(":")
    game_id, start_pos, end_pos = data[1], data[2], data[3]

    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])

    game = GAMES[game_id]
    player_id = event.sender_id
    board = game["board"]

    if player_id != game["turn"]:
        return await event.answer(client.getstrings(STRINGS)["not_your_turn"], alert=True)

    move = chess.Move.from_uci(start_pos + end_pos)

    if move in board.legal_moves:
        board.push(move)

        if board.is_checkmate():
            text = client.getstrings(STRINGS)["win_message"].format(player_id, display_board(board))
            del GAMES[game_id]
        elif board.is_stalemate() or board.is_insufficient_material():
            text = client.getstrings(STRINGS)["draw_message"].format(display_board(board))
            del GAMES[game_id]
        else:
            game["turn"] = game["player2"] if game["turn"] == game["player1"] else game["player1"]
            text = client.getstrings(STRINGS)["turn_message"].format(game["turn"], display_board(board))
            buttons = generate_board_buttons(board, game_id)

        await event.edit(text, buttons=buttons)
    else:
        await event.answer(client.getstrings(STRINGS)["invalid_move"], alert=True)