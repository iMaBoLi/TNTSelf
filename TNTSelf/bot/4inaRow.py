from TNTSelf import client
from telethon import events
from telethon import Button
import random

client = client.bot

# Game state and players
games = {}
pending_games = {}

# 4-in-a-Row board setup
ROWS = 8
COLS = 10

# Function to create an empty board
def create_empty_board():
    return [[' ' for _ in range(COLS)] for _ in range(ROWS)]

# Function to display the board
def display_board(board):
    return "\n".join(["|⚪" + "|⚪".join(row) + "|" for row in board])

# Function to create inline buttons for the board
def create_board_buttons(game_id):
    buttons = []
    for col in range(COLS):
        buttons.append(Button.inline(str(col + 1), f'drop:{game_id}:{col}'))
    return [buttons]

# Function to check for a win
def check_winner(board, piece):
    # Check horizontal locations
    for row in range(ROWS):
        for col in range(COLS - 3):
            if all(board[row][col + i] == piece for i in range(4)):
                return True
    # Check vertical locations
    for row in range(ROWS - 3):
        for col in range(COLS):
            if all(board[row + i][col] == piece for i in range(4)):
                return True
    # Check positively sloped diagonals
    for row in range(ROWS - 3):
        for col in range(COLS - 3):
            if all(board[row + i][col + i] == piece for i in range(4)):
                return True
    # Check negatively sloped diagonals
    for row in range(3, ROWS):
        for col in range(COLS - 3):
            if all(board[row - i][col + i] == piece for i in range(4)):
                return True
    return False

# Event to start the game
@client.on(events.NewMessage(pattern='/start4inarow'))
async def start_4inarow(event):
    chat_id = event.chat_id
    user_id = event.sender_id
    if chat_id not in pending_games:
        # Register the first player (the one who sent the /start4inarow command)
        pending_games[chat_id] = {'player1': user_id, 'player2': None}
        # Create an inline button for the second player
        buttons = [[Button.inline('Register as Player 2', 'register:4inarow:player2')]]
        await event.respond('4-in-a-Row game started! Click the button below to register as Player 2:', buttons=buttons)
    else:
        await event.respond('A game is already waiting for Player 2.')

# Event to register Player 2
@client.on(events.CallbackQuery(pattern=r'register:4inarow:player2'))
async def register_player2(event):
    chat_id = event.chat_id
    user_id = event.sender_id
    if chat_id in pending_games:
        if pending_games[chat_id]['player2'] is None:
            if user_id != pending_games[chat_id]['player1']:
                # Register Player 2
                pending_games[chat_id]['player2'] = user_id
                # Create a unique game ID using both player IDs
                game_id = f"{pending_games[chat_id]['player1']}:{pending_games[chat_id]['player2']}"
                games[game_id] = {
                    'board': create_empty_board(),
                    'turn': 'player1',  # Player 1 starts
                    'players': {
                        pending_games[chat_id]['player1']: '🔴',  # Player 1 is Red
                        pending_games[chat_id]['player2']: '🟡'   # Player 2 is Yellow
                    },
                    'moves': 0
                }
                buttons = create_board_buttons(game_id)
                await event.respond(
                    f'4-in-a-Row game started!\n'
                    f'Player 1 (🔴): {pending_games[chat_id]["player1"]}\n'
                    f'Player 2 (🟡): {pending_games[chat_id]["player2"]}\n'
                    f'It\'s {games[game_id]["turn"]}\'s turn.\n'
                    f'{display_board(games[game_id]["board"])}',
                    buttons=buttons)
                del pending_games[chat_id]
            else:
                await event.answer('You cannot register as Player 2!')
        else:
            await event.answer('Player 2 has already registered.')
    else:
        await event.answer('No game is waiting for registration.')

# Event to handle dropping a piece
@client.on(events.CallbackQuery(pattern=r'drop\:(\d+)\:(\d+)\:(\d+)'))
async def handle_drop(event):
    data = event.data.decode('utf-8')
    _, player1, player2, col = data.split(':')
    game_id = f"{player1}:{player2}"
    col = int(col)
    game = games.get(game_id)
    if game:
        player_id = event.sender_id
        current_player = 'player1' if player_id == int(game_id.split(':')[0]) else 'player2'
        if current_player == game['turn']:
            # Find the first empty row in the selected column
            for row in range(ROWS - 1, -1, -1):
                if game['board'][row][col] == ' ':
                    # Drop the piece
                    game['board'][row][col] = game['players'][player_id]
                    game['moves'] += 1
                    # Check for a win
                    if check_winner(game['board'], game['players'][player_id]):
                        await event.respond(f'{current_player} ({game["players"][player_id]}) wins!\n{display_board(game["board"])}')
                        del games[game_id]
                        return
                    # Check for a draw
                    if game['moves'] == ROWS * COLS:
                        await event.respond(f'It\'s a draw!\n{display_board(game["board"])}')
                        del games[game_id]
                        return
                    # Switch turns
                    game['turn'] = 'player2' if game['turn'] == 'player1' else 'player1'
                    buttons = create_board_buttons(game_id)
                    await event.edit(
                        f'It\'s {game["turn"]}\'s turn.\n'
                        f'{display_board(game["board"])}',
                        buttons=buttons)
                    return
            await event.answer('This column is full!')
        else:
            await event.answer('It\'s not your turn!')
    else:
        await event.answer('Game not found!')