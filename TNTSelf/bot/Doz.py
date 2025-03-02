from TNTSelf import client
from telethon import events
from telethon import Button
import random

client = client.bot

games = {}
pending_games = {}

# Function to create the game board
def create_board(game_id):
    board = games[game_id]['board']
    buttons = []
    for i in range(3):
        row = []
        for j in range(3):
            row.append(Button.inline(board[i][j], f'move_{game_id}_{i}_{j}'))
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
    if chat_id not in pending_games:
        pending_games[chat_id] = {'players': {}}
        # Create two inline buttons for registration
        buttons = [
            [Button.inline('Player 1 (Click to Register)', 'register_1')],
            [Button.inline('Player 2 (Click to Register)', 'register_2')]]
        await event.respond('Click one of the buttons below to register for Tic-Tac-Toe:', buttons=buttons)
    else:
        await event.respond('A game is already waiting for players.')

# Event to handle player registration
@client.on(events.CallbackQuery(pattern=r'register_(\d+)'))
async def register_player(event):
    chat_id = event.chat_id
    user_id = event.sender_id
    button_id = event.pattern_match.group(1)  # Either '1' or '2'

    if chat_id in pending_games:
        if user_id not in pending_games[chat_id]['players'].values():
            # Register the player and update the button text with a checkmark
            pending_games[chat_id]['players'][button_id] = user_id
            buttons = [
                [Button.inline('Player 1 ✔️' if '1' in pending_games[chat_id]['players'] else 'Player 1 (Click to Register)', 'register_1')],
                [Button.inline('Player 2 ✔️' if '2' in pending_games[chat_id]['players'] else 'Player 2 (Click to Register)', 'register_2')]]
            await event.edit('Click one of the buttons below to register for Tic-Tac-Toe:', buttons=buttons)

            # Start the game if both players are registered
            if len(pending_games[chat_id]['players']) == 2:
                player1_id = pending_games[chat_id]['players']['1']
                player2_id = pending_games[chat_id]['players']['2']
                starter = random.choice(['1', '2'])
                game_id = f"{chat_id}_{player1_id}_{player2_id}"
                games[game_id] = {
                    'board': [[' ' for _ in range(3)] for _ in range(3)],
                    'turn': 'X' if starter == '1' else 'O',
                    'players': {player1_id: 'X', player2_id: 'O'}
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
            await event.answer('You have already registered.')
    else:
        await event.answer('No game is waiting for registrations.')

# Event to handle player moves
@client.on(events.CallbackQuery(pattern=r'move_(\d+_\d+_\d+)_(\d+)_(\d+)'))
async def handle_move(event):
    data = event.data.decode('utf-8')
    if data.startswith('move_'):
        _, game_id, row, col = data.split('_')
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