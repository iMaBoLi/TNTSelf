from TNTSelf import client
from TNTSelf.functions import economy
from TNTSelf.compat import Button
from TNTSelf.functions.gametools import Lobby
import random
import time
import uuid

import chess

__NAME__ = "Chess"
__INFO__ = {
    "Help": "To Create Chess Game And Play With Friends!",
    "Commands": {
        "{CMD}GMChess": {
            "Help": "To Play Chess Game",
            "Note": "Tap A Piece To See Its Legal Moves, Then Tap A ✅ Square. Pawns Can Promote To Any Piece, And Castling And En Passant Work. Players Can Resign Or Offer A Draw From The Buttons Below The Board."
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "start_game": "**֍ New Chess Game Started!**\n\n**{STR} Click The Button Below To Join To Game:**",
    "already_registered": "❌ Game Is Full, Players Already Joined To Game!",
    "cant_play_against_self": "❌ You Cannot Play Against Yourself!",
    "game_started": "**֍ New Chess Game Started!**\n\n**{STR} Players:**\n\n{}: ( `⚪` - White )\n{}: ( `⚫` - Black )\n\n**{STR} Its** ( {} - `{}` ) **Turn!**",
    "game_not_found": "**{STR} The Game Is Already Ended Or Not Found!**",
    "not_your_turn": "❌ Its Not Your Turn!",
    "not_player": "❌ You Are Not Playing In This Game!",
    "invalid_move": "❌ Invalid Move!",
    "check_message": "\n\n**֍ Check!**",
    "win_message": "**{STR} Game Is Ended!**\n\n**֍ Player** ( {} - `{}` ) **Wins!**\n\n{}",
    "resign_message": "**{STR} Game Is Ended!**\n\n**֍ Player** ( {} ) **Resigned!**\n**֍ Winner:** ( {} - `{}` )",
    "draw_message": "**{STR} Game Is Ended!**\n\n**֍ Its A Draw!** ( `{}` )",
    "turn_message": "**{STR} Its** ( {} - `{}` ) **Turn!**\n**{STR} Last Move:** `{}`\n**{STR} Move:** `{}`{}{}",
    "selected": "**{STR} Selected:** `{}` ( `{}` )\n**{STR} Its** ( {} - `{}` ) **Turn!**",
    "promote": "**{STR} Choose A Promotion Piece:**",
    "draw_offer": "\n\n🤝 {} **Offered A Draw!** The Other Player Can Accept It With The Draw Button.",
    "draw_offered": "🤝 Draw Offered!",
    "captured": "\n**{STR} Captured:** {} | {}",
}

GAMES = {}
MAX_AGE = 6 * 3600
PIECES = {"P": "♙", "N": "♘", "B": "♗", "R": "♖", "Q": "♕", "K": "♔", "p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛", "k": "♚"}
WORTH = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}


def mention(user_id):
    return f"[{user_id}](tg://user?id={user_id})"


def prune():
    limit = time.time() - MAX_AGE
    for key in [k for k, g in GAMES.items() if g["created"] < limit]:
        del GAMES[key]


def color_of(game, user_id):
    if user_id == game["player1"]:
        return chess.WHITE
    if user_id == game["player2"]:
        return chess.BLACK
    return None


def user_of(game, color):
    return game["player1"] if color == chess.WHITE else game["player2"]


def emoji_of(color):
    return "⚪" if color == chess.WHITE else "⚫"


def captured_text(board, show=True):
    """Pieces each side has lost, derived from the starting material."""
    if not show:
        return ""
    start = {chess.PAWN: 8, chess.KNIGHT: 2, chess.BISHOP: 2, chess.ROOK: 2, chess.QUEEN: 1}
    lost = {chess.WHITE: "", chess.BLACK: ""}
    for color in (chess.WHITE, chess.BLACK):
        for piece_type, total in start.items():
            missing = total - len(board.pieces(piece_type, color))
            if missing > 0:
                lost[color] += PIECES[chess.Piece(piece_type, color).symbol()] * missing
    if not lost[chess.WHITE] and not lost[chess.BLACK]:
        return ""
    return client.getstrings(STRINGS)["captured"].format(lost[chess.WHITE] or "-", lost[chess.BLACK] or "-")


def action_row(game_id):
    row = [Button.inline("🏳️ Resign", f"ResignChess:{game_id}")]
    game = GAMES.get(game_id)
    if not game or game["settings"]["drawoffer"] == "On":
        row.append(Button.inline("🤝 Draw", f"DrawChess:{game_id}"))
    return row


def generate_chess_buttons(board, game_id, marks=None, selected=None):
    """8x8 board; `marks` maps a target square to the callback data of that move."""
    marks = marks or {}
    rows = []
    for rank in range(8):
        row = []
        for file in range(8):
            square = chess.square(file, 7 - rank)
            if square in marks:
                label = "✅" if not board.piece_at(square) else "❌"
                row.append(Button.inline(label, marks[square]))
                continue
            piece = board.piece_at(square)
            if piece:
                label = PIECES[piece.symbol()]
                if square == selected:
                    label = "🔹"
            else:
                label = "▫️" if (file + rank) % 2 == 0 else "▪️"
            row.append(Button.inline(label, f"SelectChess:{game_id}:{square}"))
        rows.append(row)
    rows.append(action_row(game_id))
    return rows


def turn_text(game, extra=""):
    board = game["board"]
    color = board.turn
    check = client.getstrings(STRINGS)["check_message"] if board.is_check() else ""
    text = client.getstrings(STRINGS)["turn_message"].format(
        mention(user_of(game, color)), emoji_of(color), game.get("last") or "-", board.fullmove_number, check, captured_text(board, game["settings"]["captured"] == "On"))
    return text + extra


@client.Command(command="GMChess")
async def startchessgame(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "chessGAME")
    await res[0].click(event.chat_id)
    await event.delete()


@client.Inline(pattern="chessGAME")
async def inlinechessgame(event):
    prune()
    game_id = uuid.uuid4().hex[:12]
    GAMES[game_id] = LOBBY.new(event, {"board": chess.Board(), "last": "", "draw": None})
    await event.answer([LOBBY.article(event, game_id, GAMES[game_id], "TNTSelf - Chess Game 🎮")])


async def startchess(event, games, game_id, game):
    color = game["settings"]["color"]
    if color == "Random":
        color = random.choice(["White", "Black"])
    if color == "Black":
        game["player1"], game["player2"] = game["player2"], game["player1"]
    text = client.getstrings(STRINGS)["game_started"].format(mention(game["player1"]), mention(game["player2"]),
                                                             mention(game["player1"]), "⚪")
    await event.edit(text=text, buttons=generate_chess_buttons(game["board"], game_id))


LOBBY = Lobby("Chess", "Chess", "♟", [
    ("color", "Host Plays", ["White", "Black", "Random"]),
    ("drawoffer", "Draw Offers", ["On", "Off"]),
    ("captured", "Captured Pieces", ["On", "Off"]),
], lambda: GAMES, lambda games: None, startchess)


def data_parts(event):
    return event.data.decode("utf-8").split(":")[1:]


async def finish(event, game_id, text):
    GAMES.pop(game_id, None)
    await event.edit(text=text, buttons=None)


@client.Callback(data=r"SelectChess:(.*?):(\d+)", onlysubs=False)
async def selectpiecegame(event):
    game_id, square = data_parts(event)
    square = int(square)
    game = GAMES.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    board = game["board"]
    color = color_of(game, event.sender_id)
    if color is None:
        return await event.answer(client.getstrings(STRINGS)["not_player"], alert=True)
    if board.turn != color:
        return await event.answer(client.getstrings(STRINGS)["not_your_turn"], alert=True)
    piece = board.piece_at(square)
    if not piece or piece.color != color:
        return await event.answer(client.getstrings(STRINGS)["invalid_move"], alert=True)
    marks = {}
    for move in board.legal_moves:
        if move.from_square == square:
            marks[move.to_square] = f"MoveChess:{game_id}:{square}:{move.to_square}"
    if not marks:
        return await event.answer(client.getstrings(STRINGS)["invalid_move"], alert=True)
    text = client.getstrings(STRINGS)["selected"].format(PIECES[piece.symbol()], chess.square_name(square),
                                                        mention(event.sender_id), emoji_of(color))
    buttons = generate_chess_buttons(board, game_id, marks, selected=square)
    await event.edit(text=text, buttons=buttons)


async def apply_move(event, game_id, game, move):
    board = game["board"]
    mover = board.turn
    game["last"] = board.san(move)
    board.push(move)
    game["draw"] = None
    if board.is_checkmate():
        text = client.getstrings(STRINGS)["win_message"].format(mention(user_of(game, mover)), emoji_of(mover), f"`{game['last']}`")
        return await finish(event, game_id, text + economy.duel(game, user_of(game, mover), "Chess"))
    reason = ("Stalemate" if board.is_stalemate() else "Insufficient Material" if board.is_insufficient_material()
              else "75-move Rule" if board.is_seventyfive_moves() else "Fivefold Repetition" if board.is_fivefold_repetition() else "")
    if reason:
        return await finish(event, game_id, client.getstrings(STRINGS)["draw_message"].format(reason) + economy.draw(game, "Chess"))
    await event.edit(text=turn_text(game), buttons=generate_chess_buttons(board, game_id))


@client.Callback(data=r"MoveChess:(.*?):(\d+):(\d+)", onlysubs=False)
async def move_piece(event):
    game_id, from_square, to_square = data_parts(event)
    from_square, to_square = int(from_square), int(to_square)
    game = GAMES.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    board = game["board"]
    color = color_of(game, event.sender_id)
    if color is None:
        return await event.answer(client.getstrings(STRINGS)["not_player"], alert=True)
    if board.turn != color:
        return await event.answer(client.getstrings(STRINGS)["not_your_turn"], alert=True)
    piece = board.piece_at(from_square)
    promotes = piece and piece.piece_type == chess.PAWN and chess.square_rank(to_square) in (0, 7)
    if promotes:
        buttons = [[Button.inline(PIECES[chess.Piece(kind, color).symbol()], f"PromoChess:{game_id}:{from_square}:{to_square}:{kind}")
                    for kind in (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT)]]
        return await event.edit(text=client.getstrings(STRINGS)["promote"], buttons=buttons)
    move = chess.Move(from_square, to_square)
    if move not in board.legal_moves:
        return await event.answer(client.getstrings(STRINGS)["invalid_move"], alert=True)
    await apply_move(event, game_id, game, move)


@client.Callback(data=r"PromoChess:(.*?):(\d+):(\d+):(\d)", onlysubs=False)
async def promote_piece(event):
    game_id, from_square, to_square, kind = data_parts(event)
    game = GAMES.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    board = game["board"]
    if color_of(game, event.sender_id) != board.turn:
        return await event.answer(client.getstrings(STRINGS)["not_your_turn"], alert=True)
    move = chess.Move(int(from_square), int(to_square), promotion=int(kind))
    if move not in board.legal_moves:
        return await event.answer(client.getstrings(STRINGS)["invalid_move"], alert=True)
    await apply_move(event, game_id, game, move)


@client.Callback(data=r"ResignChess:(.*?)", onlysubs=False)
async def resign_chess(event):
    game_id = data_parts(event)[0]
    game = GAMES.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    color = color_of(game, event.sender_id)
    if color is None:
        return await event.answer(client.getstrings(STRINGS)["not_player"], alert=True)
    winner = not color
    text = client.getstrings(STRINGS)["resign_message"].format(mention(event.sender_id), mention(user_of(game, winner)), emoji_of(winner))
    await finish(event, game_id, text + economy.duel(game, user_of(game, winner), "Chess"))


@client.Callback(data=r"DrawChess:(.*?)", onlysubs=False)
async def draw_chess(event):
    game_id = data_parts(event)[0]
    game = GAMES.get(game_id)
    if not game:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    if color_of(game, event.sender_id) is None:
        return await event.answer(client.getstrings(STRINGS)["not_player"], alert=True)
    if game["settings"]["drawoffer"] != "On":
        return await event.answer("🚫 Draw Offers Are Disabled In This Game!", alert=True)
    if game["draw"] and game["draw"] != event.sender_id:
        return await finish(event, game_id, client.getstrings(STRINGS)["draw_message"].format("Agreement") + economy.draw(game, "Chess"))
    game["draw"] = event.sender_id
    await event.answer(client.getstrings(STRINGS)["draw_offered"])
    text = turn_text(game, client.getstrings(STRINGS)["draw_offer"].format(mention(event.sender_id)))
    await event.edit(text=text, buttons=generate_chess_buttons(game["board"], game_id))
