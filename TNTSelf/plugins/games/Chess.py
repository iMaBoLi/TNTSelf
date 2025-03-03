from TNTSelf import client
from telethon import events, Button
import uuid
import random
import chess

__INFO__ = {
    "Category": "Games",
    "Name": "Chess",
    "Info": {
        "Help": "To Create Chess Game And Play With Friends!",
        "Commands": {
            "{CMD}Gchess": {
                "Help": "To Play Chess",
            },
        },
    },
}
client.functions.AddInfo(__INFO__)

STRINGS = {
    "start_game": "**♟ New Chess Game Started!**\n\n**{STR} Click The Button Below To Join The Game:**",
    "already_registered": "❌ Game Is Full, Players Already Joined To Game!",
    "cant_play_against_self": "❌ You Cannot Play Against Yourself!",
    "game_started": "**♟ Chess Game Started!**\n\n**{STR} Players:**\n\n`{}` : (⚪ White)\n`{}` : (⚫ Black)\n\n**{STR} It's** `{}` **Turn!**\n\n`{}`",
    "game_not_found": "**{STR} The Game Is Already Ended Or Not Found!**",
    "not_your_turn": "❌ It's Not Your Turn!",
    "invalid_selection": "❌ Invalid Selection!",
    "selected_piece": "✅ Selected `{}` at `{}`. Now select destination.",
    "invalid_move": "❌ Invalid Move!",
    "win_message": "**{STR} Game Over!**\n\n🏆 **Winner:** `{}`\n\n`{}`",
    "draw_message": "**{STR} Game Over!**\n\n**⚖️ It's A Draw!**\n\n`{}`",
    "turn_message": "`{STR} Next . . .`\n\n**{STR} It's** `{}` **Turn!**\n\n`{}`",
}

PIECE_SYMBOLS = {
    'p': '♟', 'r': '♜', 'n': '♞', 'b': '♝', 'q': '♛', 'k': '♚',
    'P': '♙', 'R': '♖', 'N': '♘', 'B': '♗', 'Q': '♕', 'K': '♔', '.': '⬜'
}

GAMES = {}

def generate_board_buttons(board, game_id):
    buttons = []
    board_str = str(board).replace(" ", "").split("\n")
    
    for i, row in enumerate(board_str):
        buttons.append([Button.inline(PIECE_SYMBOLS[ch], f"SelectChess:{game_id}:{8-i}{chr(97+j)}") for j, ch in enumerate(row)])
    
    return buttons

@client.Command(command="Gchess")
async def start_chess(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "chessGAME")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="chessGAME")
async def inline_chess(event):
    game_id = str(uuid.uuid4())
    GAMES[game_id] = {
        "player1": event.sender_id,
        "player2": None,
        "board": chess.Board(),
        "turn": None,
        "selected": None
    }
    text = client.getstrings(STRINGS)["start_game"]
    buttons = [[Button.inline("• Join Game •", f"JoinChess:{game_id}")]]
    await event.answer([event.builder.article("Chess Game ♟", text=text, buttons=buttons)])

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
        GAMES[game_id]["turn"] = GAMES[game_id]["player1"]
        text = client.getstrings(STRINGS)["game_started"].format(GAMES[game_id]["player1"], GAMES[game_id]["player2"], GAMES[game_id]["turn"], str(GAMES[game_id]["board"]))
        buttons = generate_board_buttons(GAMES[game_id]["board"], game_id)
        await event.edit(text=text, buttons=buttons)
    else:
        await event.answer(client.getstrings(STRINGS)["already_registered"])

@client.Callback(data=r"SelectChess:(.*?):(\d[a-h])", onlysubs=False)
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

    piece = board.piece_at(chess.parse_square(pos))

    if piece and ((piece.color and player_id == game["player1"]) or (not piece.color and player_id == game["player2"])):
        game["selected"] = pos
        await event.answer(client.getstrings(STRINGS)["selected_piece"].format(PIECE_SYMBOLS[str(piece)], pos), alert=True)
    else:
        await event.answer(client.getstrings(STRINGS)["invalid_selection"], alert=True)

@client.Callback(data=r"MoveChess:(.*?):(\d[a-h]):(\d[a-h])", onlysubs=False)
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
            text = client.getstrings(STRINGS)["win_message"].format(player_id, str(board))
            buttons = []
            del GAMES[game_id]
        elif board.is_stalemate() or board.is_insufficient_material():
            text = client.getstrings(STRINGS)["draw_message"].format(str(board))
            buttons = []
            del GAMES[game_id]
        else:
            game["turn"] = game["player2"] if game["turn"] == game["player1"] else game["player1"]
            text = client.getstrings(STRINGS)["turn_message"].format(game["turn"], str(board))
            buttons = generate_board_buttons(board, game_id)

        await event.edit(text=text, buttons=buttons)
    else:
        await event.answer(client.getstrings(STRINGS)["invalid_move"], alert=True)