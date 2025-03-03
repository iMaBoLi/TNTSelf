from TNTSelf import client
from telethon import events, Button
import uuid  

client = client.bot

# Board dimensions
ROWS = 8
COLS = 8

# Game state
games = {}
pending_games = {}

# Create an empty board
def create_empty_board():
    return [['⚪' for _ in range(COLS)] for _ in range(ROWS)]

# Display the board as text
def display_board(board):
    return "\n".join(["|" + "|".join(row) + "|"] for row in board)

# Generate inline buttons for the board
def create_board_buttons(game_id):
    return [[Button.inline(str(col + 1), f'drop:{game_id}:{col}') for col in range(COLS)]]

# Check for a winner
def check_winner(board, piece):
    for row in range(ROWS):
        for col in range(COLS - 3):
            if all(board[row][col + i] == piece for i in range(4)):
                return True
    for row in range(ROWS - 3):
        for col in range(COLS):
            if all(board[row + i][col] == piece for i in range(4)):
                return True
    for row in range(ROWS - 3):
        for col in range(COLS - 3):
            if all(board[row + i][col + i] == piece for i in range(4)):
                return True
    for row in range(3, ROWS):
        for col in range(COLS - 3):
            if all(board[row - i][col + i] == piece for i in range(4)):
                return True
    return False

# Start game event
@client.on(events.NewMessage(pattern='/start4inarow'))
async def start_4inarow(event):
    chat_id = event.chat_id
    user_id = event.sender_id

    game_id = str(uuid.uuid4())  
    pending_games[game_id] = {'chat_id': chat_id, 'player1': user_id, 'player2': None}

    buttons = [[Button.inline('Join as Player 2', f'register:{game_id}:player2')]]
    await event.respond('4-in-a-Row started! Click the button below to join as Player 2:', buttons=buttons)

# Register Player 2
@client.on(events.CallbackQuery(pattern=r'register:(.*?):player2'))
async def register_player2(event):
    data = event.data.decode('utf-8')
    game_id = data.split(':')[1]
    user_id = event.sender_id

    if game_id not in pending_games:
        await event.answer('Game not found.')
        return

    if pending_games[game_id]['player2'] is not None:
        await event.answer('Player 2 has already joined.')
        return

    if user_id == pending_games[game_id]['player1']:
        await event.answer('You cannot play against yourself!')
        return

    pending_games[game_id]['player2'] = user_id

    games[game_id] = {
        'board': create_empty_board(),
        'turn': pending_games[game_id]['player1'],
        'players': {
            pending_games[game_id]['player1']: '🔴',
            pending_games[game_id]['player2']: '🟡'
        },
        'moves': 0
    }

    buttons = create_board_buttons(game_id)
    await event.respond(
        f'4-in-a-Row started!\n'
        f'🔴 Player 1: {pending_games[game_id]["player1"]}\n'
        f'🟡 Player 2: {pending_games[game_id]["player2"]}\n'
        f'🔴 Player 1\'s turn.\n'
        f'{display_board(games[game_id]["board"])}',
        buttons=buttons
    )

    del pending_games[game_id]

# Handle piece drop
@client.on(events.CallbackQuery(pattern=r'drop:(.*?):(\d+)'))
async def handle_drop(event):
    data = event.data.decode('utf-8')
    parts = data.split(':')
    game_id = parts[1]
    col = int(parts[2])

    if game_id not in games:
        await event.answer('Game not found!')
        return

    game = games[game_id]
    player_id = event.sender_id

    if player_id != game['turn']:
        await event.answer('It\'s not your turn!')
        return

    for row in range(ROWS - 1, -1, -1):
        if game['board'][row][col] == '⚪':
            game['board'][row][col] = game['players'][player_id]
            game['moves'] += 1

            if check_winner(game['board'], game['players'][player_id]):
                await event.edit(f'{game["players"][player_id]} wins!\n{display_board(game["board"])}')
                del games[game_id]
                return

            if game['moves'] == ROWS * COLS:
                await event.edit(f'It\'s a draw!\n{display_board(game["board"])}')
                del games[game_id]
                return

            game['turn'] = [p for p in game['players'] if p != game['turn']][0]
            buttons = create_board_buttons(game_id)
            await event.edit(
                f'It\'s {game["players"][game["turn"]]}\'s turn.\n{display_board(game["board"])}',
                buttons=buttons
            )
            return

    await event.answer('This column is full!')