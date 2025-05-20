from TNTSelf import client
from telethon import events, Button
import uuid
import chess
import chess.engine

__NAME__ = "Chess"
__INFO__ = {
    "Help": "To Create Chess Game And Play With Friends!",
    "Commands": {
        "{CMD}GMChess": {
            "Help": "To Play Chess Game"
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "start_game": "**🎮 New Chess Game Started!**\n\n**{STR} Click The Button Below To Join To Game:**",
    "already_registered": "❌ Game Is Full, Players Already Joined To Game!",
    "cant_play_against_self": "❌ You Cannot Play Against Yourself!",
    "game_started": "**🎮 New Chess Game Started!**\n\n**{STR} Players:**\n\n`{}` : ( `⚪` - White )\n`{}` : ( `⚫` - Black )\n\n**{STR} Its** ( `{}` - `{}` ) **Turn!**\n\n{}",
    "game_not_found": "**{STR} The Game Is Already Ended Or Not Found!**",
    "not_your_turn": "❌ Its Not Your Turn!",
    "invalid_move": "❌ Invalid Move!",
    "win_message": "**{STR} Game Is Ended!**\n\n**🎉 Player** ( `{}` - `{}` ) **Wins!**\n\n{}",
    "draw_message": "**{STR} Game Is Ended!**\n\n**⚖️ Its A Draw!**\n\n{}",
    "turn_message": "`{STR} Next . . .`\n\n**{STR} Its** ( `{}` - `{}` ) **Turn!**\n\n{}",
}

GAMES = {}

@client.Command(command="GMChess")
async def startchessgame(event):
    await event.edit(client.STRINGS["wait"])
    chatid = event.chat_id
    res = await event.client.inline_query(client.bot.me.username, "chessGAME")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="chessGAME")
async def inlinechessgame(event):
    game_id = str(uuid.uuid4())
    GAMES[game_id] = {
        "player1": event.sender_id,
        "player2": None,
        "board": chess.Board(),
        "turn": None,
    }
    text = client.getstrings(STRINGS)["start_game"]
    buttons = [[Button.inline("• Join Game •", f"JoinChess:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Chess Game 🎮", text=text, buttons=buttons)])

def generate_chess_buttons(board, game_id):
    piece_emojis = {
        "P": "♙", "N": "♘", "B": "♗", "R": "♖", "Q": "♕", "K": "♔", 
        "p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛", "k": "♚", 
    }
    buttons = []
    for rank in range(8):
        row_buttons = []
        for file in range(8):
            square = chess.square(file, 7 - rank)
            piece = board.piece_at(square)
            text = piece_emojis.get(piece.symbol(), " ") if piece else " "
            row_buttons.append(Button.inline(text, f"SelectChess:{game_id}:{square}"))
        buttons.append(row_buttons)
    return buttons

@client.Callback(data=r"JoinChess:(.*?)", onlysubs=False)
async def joinchessgame(event):
    game_id = event.data.decode("utf-8").split(":")[1]
    user_id = event.sender_id
    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    
    if GAMES[game_id]["player2"] is None:
        if user_id == GAMES[game_id]["player1"]:
            return await event.answer(client.getstrings(STRINGS)["cant_play_against_self"], alert=True)

        GAMES[game_id]["player2"] = user_id
        GAMES[game_id]["turn"] = GAMES[game_id]["player1"]
        text = client.getstrings(STRINGS)["game_started"].format(
            GAMES[game_id]["player1"], GAMES[game_id]["player2"],
            GAMES[game_id]["turn"], "⚪" if GAMES[game_id]["turn"] == GAMES[game_id]["player1"] else "⚫",
            GAMES[game_id]["board"]
        )
        buttons = generate_chess_buttons(GAMES[game_id]["board"], game_id)
        await event.edit(text=text, buttons=buttons)
    else:
        await event.answer(client.getstrings(STRINGS)["already_registered"])

@client.Callback(data=r"SelectChess:(.*?):(\d+)", onlysubs=False)
async def selectpiecegame(event):
    game_id, square = event.data.decode("utf-8").split(":")[1:]
    square = int(square)
    
    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    
    game = GAMES[game_id]
    board = game["board"]
    
    if event.sender_id != game["turn"]:
        return await event.answer(client.getstrings(STRINGS)["not_your_turn"], alert=True)

    piece = board.piece_at(square)
    if not piece or (piece.color == chess.WHITE and game["turn"] != game["player1"]) or (piece.color == chess.BLACK and game["turn"] != game["player2"]):
        return await event.answer(client.getstrings(STRINGS)["invalid_move"], alert=True)

    legal_moves = [move.to_square for move in board.legal_moves if move.from_square == square]
    buttons = generate_chess_buttons(board, game_id)
    
    for move in legal_moves:
        rank, file = chess.square_rank(move), chess.square_file(move)
        buttons[7 - rank][file] = Button.inline("✅", f"MoveChess:{game_id}:{square}:{move}")

    await event.edit(text=f"Selected piece: `{piece.symbol()}`", buttons=buttons)

@client.Callback(data=r"MoveChess:(.*?):(\d+):(\d+)", onlysubs=False)
async def move_piece(event):
    game_id, from_square, to_square = event.data.decode("utf-8").split(":")[1:]
    from_square, to_square = int(from_square), int(to_square)
    
    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    
    game = GAMES[game_id]
    board = game["board"]
    
    move = chess.Move(from_square, to_square)
    if move not in board.legal_moves:
        return await event.answer(client.getstrings(STRINGS)["invalid_move"], alert=True)

    board.push(move)
    
    check_text = ""
    if board.is_check():
        check_text = client.getstrings(STRINGS)["check_message"]

    if board.is_checkmate():
        winner = game["player1"] if board.turn == chess.BLACK else game["player2"]
        winemoji = "⚪" if winner == game["player1"] else "⚫", 
        text = client.getstrings(STRINGS)["win_message"].format(winner, winemoji, board)
        text += check_text
        await event.edit(text=text)
        del GAMES[game_id]
        return
    
    if board.is_stalemate() or board.is_insufficient_material() or board.is_seventyfive_moves():
        await event.edit(client.getstrings(STRINGS)["draw_message"].format(board))
        del GAMES[game_id]
        return

    game["turn"] = game["player1"] if board.turn == chess.WHITE else game["player2"]
    text = client.getstrings(STRINGS)["turn_message"].format(
        game["turn"], "⚪" if game["turn"] == game["player1"] else "⚫", board
    )
    buttons = generate_chess_buttons(board, game_id)
    await event.edit(text=text, buttons=buttons)