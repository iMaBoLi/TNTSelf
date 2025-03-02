from TNTSelf import client
from telethon import events
from telethon import Button
import random

client = client.bot

# Game state and players
games = {}
pending_games = {}

# Function to create the game board
def create_board(game_id):
    board = games[game_id]['board']
    buttons = []
    for i in range(3):
        row = []
        for j in range(3):
            row.append(Button.inline(board[i][j], f'move:{game_id}:{i}:{j}'))
        buttons.append(row)
    return buttons

# Function to check for a winner
def check_winner(board):
    # Check rows
    for row in board:
        if row[0] == row[1] == row[2] and row[0] != ' ':
            return row[0]
    # Check columns
    for col in range(3):
        if board[0][col] == board[1][col] == board[2][col] and board[0][col] != ' ':
            return board[0][col]
    # Check diagonals
    if board[0][0] == board[1][1] == board[2][2] and board[0][0] != ' ':
        return board[0][0]
    if board[0][2] == board[1][1] == board[2][0] and board[0][2] != ' ':
        return board[0][2]
    # Check for a draw
    if all(cell != ' ' for row in board for cell in row):
        return 'Draw'
    return None

# Event to start the game
@client.on(events.NewMessage(pattern='/startgame'))
async def start_game(event):
    chat_id = event.chat_id
    user_id = event.sender_id
    if chat_id not in pending_games:
        # Register the first player (the one who sent the /startgame command)
        pending_games[chat_id] = {'player1': user_id, 'player2': None}
        # Create an inline button for the second player
        buttons = [[Button.inline('Register as Player 2', 'register:player2')]]
        await event.respond('Tic-Tac-Toe game started! Click the button below to register as Player 2:', buttons=buttons)
    else:
        await event.respond('A game is already waiting for Player 2.')

# Event to register Player 2
@client.on(events.CallbackQuery(pattern=r'register\:player2'))
async def register_player2(event):
    chat_id = event.chat_id
    user_id = event.sender_id
    if chat_id in pending_games:
        if pending_games[chat_id]['player2'] is None:
            if user_id != pending_games[chat_id]['player1']:
                # Register Player 2
                pending_games[chat_id]['player2'] = user_id
                # Randomly decide who starts
                starter = random.choice(['player1', 'player2'])
                # Shorten game ID
                game_id = f"{user_id}{pending_games[chat_id]['player1']}"  # Simplified game ID
                games[game_id] = {
                    'board': [[' ' for _ in range(3)] for _ in range(3)],
                    'turn': 'X' if starter == 'player1' else 'O',
                    'players': {
                        pending_games[chat_id]['player1']: 'X',
                        pending_games[chat_id]['player2']: 'O'
                    }
                }
                buttons = create_board(game_id)
                await event.respond(
                    f'Game started!\n'
                    f'Player 1: X\n'
                    f'Player 2: O\n'
                    f'It\'s {games[game_id]["turn"]}\'s turn.',
                    buttons=buttons)
                del pending_games[chat_id]
            else:
                await event.answer('You cannot register as Player 2!')
        else:
            await event.answer('Player 2 has already registered.')
    else:
        await event.answer('No game is waiting for registration.')

# Event to handle player moves
@client.on(events.CallbackQuery(pattern=r'move\:(\d+)\:(\d+)\:(\d+)'))
async def handle_move(event):
    data = event.data.decode('utf-8')
    if data.startswith('move:'):
        _, game_id, row, col = data.split(':')
        row = int(row)
        col = int(col)
        game = games.get(game_id)
        if game:
            player_id = event.sender_id
            if player_id in game['players']:
                if game['turn'] == game['players'][player_id]:
                    if game['board'][row][col] == ' ':
                        game['board'][row][col] = game['turn']
                        winner = check_winner(game['board'])
                        if winner:
                            await event.respond(f'Game over! Winner: {winner}')
                            del games[game_id]
                        else:
                            game['turn'] = 'O' if game['turn'] == 'X' else 'X'
                            buttons = create_board(game_id)
                            await event.edit(f'It\'s {game["turn"]}\'s turn.', buttons=buttons)
                    else:
                        await event.answer('This cell is already taken!')
                else:
                    await event.answer('It\'s not your turn!')
            else:
                await event.answer('You are not part of this game!')