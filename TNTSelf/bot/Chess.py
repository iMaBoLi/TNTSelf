from TNTSelf import client
from telethon import events
from telethon import Button
import random

client = client.bot

# Game state and players
games = {}
pending_games = {}

# Chess board setup
initial_board = [
    ['♜', '♞', '♝', '♛', '♚', '♝', '♞', '♜'],
    ['♟', '♟', '♟', '♟', '♟', '♟', '♟', '♟'],
    [' ', ' ', ' ', ' ', ' ', ' ', ' ', ' '],
    [' ', ' ', ' ', ' ', ' ', ' ', ' ', ' '],
    [' ', ' ', ' ', ' ', ' ', ' ', ' ', ' '],
    [' ', ' ', ' ', ' ', ' ', ' ', ' ', ' '],
    ['♙', '♙', '♙', '♙', '♙', '♙', '♙', '♙'],
    ['♖', '♘', '♗', '♕', '♔', '♗', '♘', '♖']
]

# Function to display the chess board
def display_board(board):
    return "\n".join([" ".join(row) for row in board])

# Function to create inline buttons for the chess board
def create_chess_buttons(game_id, selected_piece=None):
    buttons = []
    for i in range(8):
        row = []
        for j in range(8):
            if selected_piece and selected_piece == (i, j):
                row.append(Button.inline('⬤', f'move:{game_id}:{i}:{j}'))
            else:
                row.append(Button.inline(games[game_id]['board'][i][j], f'select:{game_id}:{i}:{j}'))
        buttons.append(row)
    return buttons

# Event to start the game
@client.on(events.NewMessage(pattern='/startchess'))
async def start_chess(event):
    chat_id = event.chat_id
    user_id = event.sender_id
    if chat_id not in pending_games:
        # Register the first player (the one who sent the /startchess command)
        pending_games[chat_id] = {'player1': user_id, 'player2': None}
        # Create an inline button for the second player
        buttons = [[Button.inline('Register as Player 2', 'register:chess:player2')]]
        await event.respond('Chess game started! Click the button below to register as Player 2:', buttons=buttons)
    else:
        await event.respond('A game is already waiting for Player 2.')

# Event to register Player 2
@client.on(events.CallbackQuery(pattern=r'register\:chess\:player2'))
async def register_player2(event):
    chat_id = event.chat_id
    user_id = event.sender_id
    if chat_id in pending_games:
        if pending_games[chat_id]['player2'] is None:
            if user_id != pending_games[chat_id]['player1']:
                # Register Player 2
                pending_games[chat_id]['player2'] = user_id
                # Initialize the game
                game_id = f"{pending_games[chat_id]['player1']}:{pending_games[chat_id]['player2']}"  # Simplified game ID
                games[game_id] = {
                    'board': [row.copy() for row in initial_board],
                    'turn': 'player1',  # Player 1 starts
                    'players': {
                        pending_games[chat_id]['player1']: 'white',
                        pending_games[chat_id]['player2']: 'black'
                    },
                    'selected_piece': None
                }
                buttons = create_chess_buttons(game_id)
                await event.respond(
                    f'Chess game started!\n'
                    f'Player 1 (White): {pending_games[chat_id]["player1"]}\n'
                    f'Player 2 (Black): {pending_games[chat_id]["player2"]}\n'
                    f'It\'s {games[game_id]["turn"]}\'s turn.',
                    buttons=buttons)
                del pending_games[chat_id]
            else:
                await event.answer('You cannot register as Player 2!')
        else:
            await event.answer('Player 2 has already registered.')
    else:
        await event.answer('No game is waiting for registration.')

# Event to handle piece selection and movement
@client.on(events.CallbackQuery(pattern=r'(select|move)\:(\d+)\:(\d+)\:(\d+)\:(\d+)'))
async def handle_chess_move(event):
    data = event.data.decode('utf-8')
    action, player1, player2, row, col = data.split(':')
    game_id = f"{player1}:{player2}"
    row = int(row)
    col = int(col)
    game = games.get(game_id)
    if game:
        player_id = event.sender_id
        current_player = 'player1' if player_id == list(game['players'].keys())[0] else 'player2'
        if current_player == game['turn']:
            if action == 'select':
                # Select a piece
                piece = game['board'][row][col]
                if (piece != ' ' and
                    ((current_player == 'player1' and piece.isupper()) or
                     (current_player == 'player2' and piece.islower()))):
                    game['selected_piece'] = (row, col)
                    buttons = create_chess_buttons(game_id, (row, col))
                    await event.edit('Select a destination for the piece:', buttons=buttons)
                else:
                    await event.answer('Invalid piece selection!')
            elif action == 'move':
                # Move the selected piece
                if game['selected_piece']:
                    from_row, from_col = game['selected_piece']
                    piece = game['board'][from_row][from_col]
                    # Basic move validation (simplified)
                    if game['board'][row][col] == ' ' or (
                        (current_player == 'player1' and game['board'][row][col].islower()) or
                        (current_player == 'player2' and game['board'][row][col].isupper())):
                        # Move the piece
                        game['board'][row][col] = piece
                        game['board'][from_row][from_col] = ' '
                        game['selected_piece'] = None
                        game['turn'] = 'player2' if game['turn'] == 'player1' else 'player1'
                        buttons = create_chess_buttons(game_id)
                        await event.edit(f'It\'s {game["turn"]}\'s turn.', buttons=buttons)
                    else:
                        await event.answer('Invalid move!')
                else:
                    await event.answer('No piece selected!')
        else:
            await event.answer('It\'s not your turn!')
    else:
        await event.answer('Game not found!')