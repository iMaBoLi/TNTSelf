"""Chess between two players on an inline 8x8 glass-button board."""
import random
import time
import uuid

import chess

from TNTSelf import client
from TNTSelf.compat import Button
from TNTSelf.functions import economy
from TNTSelf.functions.gametools import Lobby

__NAME__ = "Chess"
__INFO__ = {
    "Help": "To Create Chess Game And Play With Friends!",
    "Commands": {
        "{CMD}GMChess": {
            "Help": "To Play Chess Game",
            "Note": ("Tap A Piece To See Its Legal Moves, Then Tap A Marked Square. The Host Can Set A Clock, The Board Side "
                     "And Takebacks Before Starting. Castling, En Passant, Promotion, Draw Claims, Resign And Rematch Work "
                     "From The Buttons.")
        }
    }
}
client.HELP.update({__NAME__: __INFO__})

STRINGS = {
    "start_game": "**֍ Chess**",
    "game_not_found": "**{STR} The Game Is Already Ended Or Not Found!**",
}

GAMES = {}
MAX_AGE = 6 * 3600
BLANK = "\u3164"  # an invisible letter: Telegram does not accept an empty button label
TEXT = "\ufe0e"   # draw the pieces as text, not as emoji
PIECES = {key: value + TEXT for key, value in zip("PNBRQKpnbrqk", "♙♘♗♖♕♔♟♞♝♜♛♚")}
WORTH = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}
START_COUNT = {chess.PAWN: 8, chess.KNIGHT: 2, chess.BISHOP: 2, chess.ROOK: 2, chess.QUEEN: 1}
CLOCKS = {"Off": 0, "1 Min": 60, "3 Min": 180, "5 Min": 300, "10 Min": 600, "30 Min": 1800}


# ------------------------------------------------------------------ helpers
def clean(name):
    for char in "*_`[]|~":
        name = name.replace(char, "")
    return " ".join(name.split())[:24]


def icon(color):
    return "⚪" if color == chess.WHITE else "⚫"


def name_of(game, color):
    uid = game["colors"][color]
    return f"[{game['names'].get(uid) or uid}](tg://user?id={uid})"


def color_of(game, user_id):
    return next((color for color, uid in game["colors"].items() if uid == user_id), None)


def prune():
    limit = time.time() - MAX_AGE
    for key in [k for k, g in GAMES.items() if g["created"] < limit]:
        del GAMES[key]


def remaining(game, color):
    left = game["clock"][color]
    if not game["over"] and game["board"].turn == color:
        left -= time.time() - game["since"]
    return max(0, int(left))


def clock_text(seconds):
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def captured(board, color):
    """Pieces of ``color`` that left the board, and the material it has on the board."""
    lost, material = "", 0
    for kind, total in START_COUNT.items():
        count = len(board.pieces(kind, color))
        lost += PIECES[chess.Piece(kind, color).symbol()] * max(0, total - count)
        material += WORTH[kind] * count
    return lost, material


def history(san, limit=8):
    pairs = [f"{i // 2 + 1}. {' '.join(san[i:i + 2])}" for i in range(0, len(san), 2)]
    if limit and len(pairs) > limit:
        pairs = ["..."] + pairs[-limit:]
    return "  ".join(pairs)


# ------------------------------------------------------------------ views
def text_view(game, result=None):
    board = game["board"]
    lines = ["**֍ Chess**", ""]
    for color in (chess.BLACK, chess.WHITE):
        turn = " 👈" if not game["over"] and board.turn == color else ""
        clock = f" - `{clock_text(remaining(game, color))}`" if game["clock"] else ""
        lines.append(f"{icon(color)} {name_of(game, color)}{clock}{turn}")
        if game["settings"]["captured"] == "On":
            lost, mine = captured(board, not color)[0], captured(board, color)[1]
            lead = mine - captured(board, not color)[1]
            if lost:
                lines.append(f"     {lost}" + (f" `+{lead}`" if lead > 0 else ""))
    lines.append("")
    if game["san"]:
        lines += [f"**Moves:** `{history(game['san'], 40 if game['over'] else 8)}`", ""]
    if result:
        lines.append(result)
    else:
        status = f"**Move {board.fullmove_number}** - {icon(board.turn)} To Play"
        if board.is_check():
            status += " - **Check!**"
        lines.append(status)
        if game["draw"]:
            lines.append(f"🤝 {name_of(game, color_of(game, game['draw']))} Offers A Draw.")
        if game["takeback"]:
            lines.append(f"↩️ {name_of(game, color_of(game, game['takeback']))} Asks For A Takeback.")
    return "\n".join(lines)


def board_rows(game):
    gid, board, selected = game["id"], game["board"], game["selected"]
    targets = {m.to_square: m for m in board.legal_moves if m.from_square == selected} if selected is not None else {}
    flipped = game["settings"]["side"] == "Player" and board.turn == chess.BLACK and not game["over"]
    checked = board.king(board.turn) if board.is_check() else None
    rows = []
    for rank in range(8):
        row = []
        for file in range(8):
            square = chess.square(7 - file, rank) if flipped else chess.square(file, 7 - rank)
            piece = board.piece_at(square)
            label = PIECES[piece.symbol()] if piece else BLANK
            if square in targets:
                label = f"✖{label}" if piece or board.is_en_passant(targets[square]) else "•"
            elif square == selected:
                label = f"[{label}]"
            elif square == checked:
                label = f"{label}❗"
            row.append(Button.inline(label, f"Ch:{gid}:sq:{square}"))
        rows.append(row)
    return rows


def buttons(game):
    gid = game["id"]
    rows = board_rows(game)
    if game["over"]:
        ready = f" ( {len(game['again'])}/2 )" if game["again"] else ""
        rows.append([Button.inline(f"🔁 Rematch{ready}", f"Ch:{gid}:again:0")])
        return rows
    row = [Button.inline("🤝 Draw", f"Ch:{gid}:draw:0")] if game["settings"]["drawoffer"] == "On" else []
    if game["settings"]["takeback"] == "On":
        row.append(Button.inline("↩️ Takeback", f"Ch:{gid}:back:0"))
    if game["clock"]:
        row.append(Button.inline("⏱ Clock", f"Ch:{gid}:time:0"))
    if row:
        rows.append(row)
    rows.append([Button.inline("🏳️ Resign", f"Ch:{gid}:resign:0")])
    return rows


def new_round(game):
    """Fresh board for the players in ``game['colors']``."""
    seconds = CLOCKS.get(game["settings"]["clock"], 0)
    game.update(board=chess.Board(), san=[], selected=None, draw=None, takeback=None, resign=None, over=False,
                again=set(), since=time.time(), created=time.time(),
                clock={chess.WHITE: seconds, chess.BLACK: seconds} if seconds else None)


async def refresh(event, game, result=None):
    await event.edit(text=text_view(game, result), buttons=buttons(game))


async def finish(event, game, winner, reason):
    """``winner`` is a color, or None for a draw. State is closed before the first await."""
    if game["clock"]:
        game["clock"] = {color: remaining(game, color) for color in game["clock"]}
    game.update(over=True, selected=None, draw=None, takeback=None)
    if winner is None:
        result = f"**🤝 Draw** - {reason}" + economy.draw(game, "Chess")
    else:
        result = (f"**🏆 {icon(winner)} {name_of(game, winner)} Wins** - {reason}"
                  + economy.duel(game, game["colors"][winner], "Chess"))
    await refresh(event, game, result)


def end_reason(board):
    """(winner, reason) when the position ends the game."""
    if board.is_checkmate():
        return not board.turn, "Checkmate"
    for check, reason in ((board.is_stalemate, "Stalemate"), (board.is_insufficient_material, "Insufficient Material"),
                          (board.is_seventyfive_moves, "75 Move Rule"), (board.is_fivefold_repetition, "Fivefold Repetition")):
        if check():
            return None, reason
    return None


async def play(event, game, move):
    board = game["board"]
    if game["clock"]:
        game["clock"][board.turn] = remaining(game, board.turn)
    game["san"].append(board.san(move))
    board.push(move)
    game.update(since=time.time(), selected=None, draw=None, takeback=None, resign=None)
    ended = end_reason(board)
    if ended:
        return await finish(event, game, *ended)
    await refresh(event, game)


# ------------------------------------------------------------------ start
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
    host = clean(getattr(event.from_user, "first_name", None) or "")
    GAMES[game_id] = LOBBY.new(event, {"id": game_id, "names": {event.sender_id: host}})
    await event.answer([LOBBY.article(event, game_id, GAMES[game_id], "TNTSelf - Chess Game 🎮")], cache_time=0)


async def startchess(event, games, game_id, game):
    side = game["settings"]["color"]
    if side == "Random":
        side = random.choice(["White", "Black"])
    host_color = chess.WHITE if side == "White" else chess.BLACK
    game["colors"] = {host_color: game["player1"], not host_color: game["player2"]}
    new_round(game)
    try:
        for user in await client.bot.get_users([game["player1"], game["player2"]]):
            game["names"][user.id] = clean(user.first_name or "")
    except Exception:
        client.LOGS.debug("Could not read the chess players' names", exc_info=True)
    await refresh(event, game)


LOBBY = Lobby("Chess", "Chess", "♟", [
    ("color", "Host Plays", ["White", "Black", "Random"]),
    ("clock", "Clock", list(CLOCKS)),
    ("side", "Board Side", ["White", "Player"]),
    ("takeback", "Takeback", ["On", "Off"]),
    ("drawoffer", "Draw Offers", ["On", "Off"]),
    ("captured", "Captured Pieces", ["On", "Off"]),
], lambda: GAMES, lambda games: None, startchess)


# ------------------------------------------------------------------ actions
async def tap_square(event, game, color, square):
    board = game["board"]
    if board.turn != color:
        return await event.answer("It Is Not Your Turn!", alert=True)
    selected = game["selected"]
    if selected is not None:
        move = chess.Move(selected, square)
        if chess.square_rank(square) in (0, 7) and board.piece_type_at(selected) == chess.PAWN:
            if chess.Move(selected, square, chess.QUEEN) in board.legal_moves:
                row = [Button.inline(PIECES[chess.Piece(kind, color).symbol()], f"Ch:{game['id']}:promo:{square * 10 + kind}")
                       for kind in (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT)]
                await event.answer()
                return await event.edit(text=text_view(game, "**Choose The Promotion Piece:**"),
                                        buttons=board_rows(game) + [row])
        if move in board.legal_moves:
            return await play(event, game, move)
    piece = board.piece_at(square)
    if square == selected:
        game["selected"] = None
    elif piece and piece.color == color:
        if not any(m.from_square == square for m in board.legal_moves):
            return await event.answer("This Piece Has No Legal Move.")
        game["selected"] = square
    else:
        return await event.answer("Choose One Of Your Pieces." if selected is None else "This Move Is Not Legal.")
    await refresh(event, game)


async def rematch(event, game):
    if event.sender_id in game["again"]:
        return await event.answer("Waiting For The Other Player.")
    if not economy.can_bet(event.sender_id, game):
        return await event.answer("Your Coins Are Not Enough For This Bet!", alert=True)
    game["again"].add(event.sender_id)
    if len(game["again"]) < 2:
        return await refresh(event, game, "🔁 A Rematch Was Asked For.")
    if not all(economy.can_bet(uid, game) for uid in game["colors"].values()):
        game["again"] = set()
        return await event.answer("A Player Does Not Have Enough Coins For This Bet!", alert=True)
    game["colors"] = {color: game["colors"][not color] for color in game["colors"]}
    new_round(game)
    await refresh(event, game)


@client.Callback(data=r"^Ch:([0-9a-f]+):([a-z]+):(\d+)$", onlysubs=False)
async def chess_action(event):
    game_id, action = event.data_match.group(1), event.data_match.group(2)
    arg = int(event.data_match.group(3))
    game = GAMES.get(str(game_id))
    if not game or "board" not in game:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    color = color_of(game, event.sender_id)
    if color is None:
        return await event.answer("You Are Not Playing In This Game!", alert=True)
    if action == "again":
        return await rematch(event, game) if game["over"] else await event.answer()
    if game["over"]:
        return await event.answer("The Game Is Over.")
    board = game["board"]
    if game["clock"] and not remaining(game, board.turn):
        loser = board.turn
        winner = None if board.has_insufficient_material(not loser) else not loser
        return await finish(event, game, winner, "Time Is Out")

    if action == "sq" and arg < 64:
        return await tap_square(event, game, color, arg)
    if action == "promo":
        if board.turn != color or game["selected"] is None:
            return await event.answer("It Is Not Your Turn!", alert=True)
        square, kind = divmod(arg, 10)
        move = chess.Move(game["selected"], square, promotion=kind)
        if move not in board.legal_moves:
            return await event.answer("This Move Is Not Legal.", alert=True)
        return await play(event, game, move)
    if action == "time":
        await event.answer(f"White {clock_text(remaining(game, chess.WHITE))}  -  "
                           f"Black {clock_text(remaining(game, chess.BLACK))}")
        return await refresh(event, game)
    if action == "resign":
        if game["resign"] != event.sender_id:
            game["resign"] = event.sender_id
            return await event.answer("Tap Resign Again To Confirm.", alert=True)
        return await finish(event, game, not color, "Resignation")
    if action == "draw" and game["settings"]["drawoffer"] == "On":
        if board.turn == color and board.can_claim_draw():
            return await finish(event, game, None, "Claimed By Repetition Or 50 Move Rule")
        if game["draw"] == event.sender_id:
            return await event.answer("Your Draw Offer Is Waiting.")
        if game["draw"]:
            return await finish(event, game, None, "Agreement")
        game["draw"] = event.sender_id
        await event.answer("Draw Offered.")
        return await refresh(event, game)
    if action == "back" and game["settings"]["takeback"] == "On":
        asker = game["takeback"]
        if asker == event.sender_id:
            return await event.answer("Your Request Is Waiting.")
        if asker:
            # Undo until the player who asked is on the move again.
            wanted = color_of(game, asker)
            count = 2 if board.turn == wanted else 1
            for _ in range(min(count, len(board.move_stack))):
                board.pop()
                game["san"].pop()
            if game["clock"]:
                game["since"] = time.time()
            game.update(takeback=None, draw=None, selected=None)
            return await refresh(event, game)
        # The asker needs at least one move of their own to take back.
        if len(board.move_stack) < (2 if board.turn == color else 1):
            return await event.answer("You Have No Move To Take Back.", alert=True)
        game["takeback"] = event.sender_id
        await event.answer("The Other Player Accepts With The Same Button.")
        return await refresh(event, game)
    await event.answer()
