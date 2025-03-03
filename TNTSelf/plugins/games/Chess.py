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
    "start_game": "**♟️ New Chess Game Started!**\n\n**Click The Button Below To Join The Game:**",
    "already_registered": "❌ Game Is Full, Players Already Joined!",
    "cant_play_against_self": "❌ You Cannot Play Against Yourself!",
    "game_started": "**♟️ Chess Game Started!**\n\n**Players:**\n\n`{}` : ( `⚪ White` )\n`{}` : ( `⚫ Black` )\n\n**It's** `{}`'s **Turn!**\n\n{}",
    "game_not_found": "**The Game Has Ended Or Not Found!**",
    "not_your_turn": "❌ It's Not Your Turn!",
    "invalid_move": "❌ Invalid Move! Try Again.",
    "check_message": "**♟️ Check! `{}` Must Respond!**\n\n{}",
    "win_message": "**♟️ Game Over!**\n\n🏆 **Winner:** `{}`\n\n{}",
    "draw_message": "**♟️ Game Over!**\n\n⚖️ **It's A Draw!**\n\n{}",
}

GAMES = {}

def display_chess_board(board):
    piece_symbols = {
        'p': '♟️', 'r': '♜', 'n': '♞', 'b': '♝', 'q': '♛', 'k': '♚',
        'P': '♙', 'R': '♖', 'N': '♘', 'B': '♗', 'Q': '♕', 'K': '♔', '.': '⬜'
    }
    board_str = str(board).replace(" ", "").split("\n")
    board_display = "\n".join(f"{8-i} | " + " ".join(piece_symbols[ch] for ch in row) for i, row in enumerate(board_str))
    return board_display + "\n  a b c d e f g h"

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
        "turn": None
    }
    text = client.getstrings(STRINGS)["start_game"]
    buttons = [[Button.inline("• Join Game •", f"JoinChess:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Chess ♟️", text=text, buttons=buttons)])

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
        GAMES[game_id]["players"] = {GAMES[game_id]["player1"]: "White", GAMES[game_id]["player2"]: "Black"}
        text = client.getstrings(STRINGS)["game_started"].format(GAMES[game_id]["player1"], GAMES[game_id]["player2"], GAMES[game_id]["turn"], display_chess_board(GAMES[game_id]["board"]))
        await event.edit(text=text)
    else:
        await event.answer(client.getstrings(STRINGS)["already_registered"])

@client.Callback(data=r"MoveChess:(.*?):(.+)", onlysubs=False)
async def chess_move(event):
    data = event.data.decode("utf-8").split(":")
    game_id, move = data[1], data[2]

    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    
    game = GAMES[game_id]
    player_id = event.sender_id

    if player_id != game["turn"]:
        return await event.answer(client.getstrings(STRINGS)["not_your_turn"], alert=True)

    board = game["board"]

    if move not in [m.uci() for m in board.legal_moves]:
        return await event.answer(client.getstrings(STRINGS)["invalid_move"], alert=True)

    board.push_uci(move)

    if board.is_checkmate():
        text = client.getstrings(STRINGS)["win_message"].format(player_id, display_chess_board(board))
        await event.edit(text=text)
        del GAMES[game_id]
        return

    if board.is_stalemate() or board.is_insufficient_material() or board.is_seventyfive_moves():
        text = client.getstrings(STRINGS)["draw_message"].format(display_chess_board(board))
        await event.edit(text=text)
        del GAMES[game_id]
        return

    game["turn"] = game["player2"] if game["turn"] == game["player1"] else game["player1"]

    if board.is_check():
        text = client.getstrings(STRINGS)["check_message"].format(game["turn"], display_chess_board(board))
    else:
        text = "**♟️ Chess Game**\n\n**It's** `{}`'s **Turn!**\n\n{}".format(game["turn"], display_chess_board(board))
    
    await event.edit(text=text)