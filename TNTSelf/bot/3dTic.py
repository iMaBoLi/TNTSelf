from TNTSelf import client
from telethon import events, Button

client = client.bot

# Game dimensions
SIZE = 3

# Active games
games = {}

# Create an empty 3×3×3 board
def create_empty_board():
    return [[[None for _ in range(SIZE)] for _ in range(SIZE)] for _ in range(SIZE)]

# Display the board in text format
def display_board(board):
    text = ""
    for z in range(SIZE):
        text += f"Layer {z + 1}:\n"
        for y in range(SIZE):
            row = [board[z][y][x] if board[z][y][x] else '⬜' for x in range(SIZE)]
            text += " | ".join(row) + "\n"
        text += "\n"
    return text

# Generate inline buttons for the board
def create_board_buttons(game_id):
    buttons = []
    for z in range(SIZE):
        for y in range(SIZE):
            row_buttons = []
            for x in range(SIZE):
                row_buttons.append(Button.inline(f'{z}{y}{x}', f'move:{game_id}:{z}:{y}:{x}'))
            buttons.append(row_buttons)
        buttons.append([Button.inline("⬇ Next Layer ⬇", "noop")])  # Visual separator
    return buttons

# Check if a player has won
def check_winner(board, symbol):
    for i in range(SIZE):
        for j in range(SIZE):
            if all(board[i][j][k] == symbol for k in range(SIZE)): return True  # Rows
            if all(board[i][k][j] == symbol for k in range(SIZE)): return True  # Columns
            if all(board[k][i][j] == symbol for k in range(SIZE)): return True  # Depth

    # Diagonals in each layer
    for z in range(SIZE):
        if all(board[z][i][i] == symbol for i in range(SIZE)): return True  
        if all(board[z][i][SIZE-1-i] == symbol for i in range(SIZE)): return True  

    # Diagonals across layers
    for x in range(SIZE):
        if all(board[i][i][x] == symbol for i in range(SIZE)): return True
        if all(board[i][SIZE-1-i][x] == symbol for i in range(SIZE)): return True

    for y in range(SIZE):
        if all(board[i][y][i] == symbol for i in range(SIZE)): return True
        if all(board[i][y][SIZE-1-i] == symbol for i in range(SIZE)): return True

    # 3D diagonals
    if all(board[i][i][i] == symbol for i in range(SIZE)): return True
    if all(board[i][i][SIZE-1-i] == symbol for i in range(SIZE)): return True
    if all(board[i][SIZE-1-i][i] == symbol for i in range(SIZE)): return True
    if all(board[SIZE-1-i][i][i] == symbol for i in range(SIZE)): return True

    return False

# **Start game event**
@client.on(events.NewMessage(pattern='/start3dtic'))
async def start_game(event):
    chat_id = event.chat_id
    user_id = event.sender_id

    if chat_id in games:
        await event.respond("A game is already in progress! Please wait.")
        return

    games[chat_id] = {
        'board': create_empty_board(),
        'players': {user_id: '❌', "Player2": '⭕'},  # Second player is not assigned yet
        'turn': user_id,
        'moves': 0
    }

    buttons = [[Button.inline('Join as Player 2', 'register:3dtic')]]
    await event.respond('3D Tic-Tac-Toe started! Player 2, click the button below to join:', buttons=buttons)

# **Register second player**
@client.on(events.CallbackQuery(pattern=r'register:3dtic'))
async def register_second_player(event):
    chat_id = event.chat_id
    user_id = event.sender_id

    if chat_id in games and not games[chat_id]['players']["Player2"]:
        await event.answer('Game is already in progress or Player 2 has already joined.')
        return

    if chat_id in games and games[chat_id]['players']["Player2"]:
        games[chat_id]['players'][user_id] = '⭕'  # ثبت بازیکن دوم
        del games[chat_id]['players']["Player2"]  # حذف مقدار None

        game_id = str(chat_id).replace("-", "")
        buttons = create_board_buttons(game_id)

        await event.respond(
            f'Game started!\n'
            f'Player 1 (❌): {list(games[chat_id]["players"].keys())[0]}\n'
            f'Player 2 (⭕): {user_id}\n'
            f'It\'s Player 1\'s turn.\n{display_board(games[chat_id]["board"])}',
            buttons=buttons
        )
    else:
        await event.answer('No game found!')

# **Handle player moves**
@client.on(events.CallbackQuery(pattern=r'move\:(\d+)\:(\d+)\:(\d+)\:(\d+)'))
async def handle_move(event):
    data = event.data.decode('utf-8')
    _, chat_id, z, y, x = data.split(':')
    chat_id = int(chat_id)
    z, y, x = int(z), int(y), int(x)

    if chat_id not in games:
        await event.answer('Game not found!')
        return

    game = games[chat_id]
    player_id = event.sender_id

    if player_id != game['turn']:
        await event.answer('It\'s not your turn!')
        return

    if game['board'][z][y][x] is not None:
        await event.answer('This spot is already taken!')
        return

    # Register the move
    game['board'][z][y][x] = game['players'][player_id]
    game['moves'] += 1

    # Check for a winner
    if check_winner(game['board'], game['players'][player_id]):
        await event.edit(f'Player {player_id} ({game["players"][player_id]}) wins!\n{display_board(game["board"])}')
        del games[chat_id]
        return

    # Check for a draw
    if game['moves'] == SIZE**3:
        await event.edit(f'It\'s a draw!\n{display_board(game["board"])}')
        del games[chat_id]
        return

    # Switch turns
    game['turn'] = list(game['players'].keys())[1] if game['turn'] == list(game['players'].keys())[0] else list(game['players'].keys())[0]
    buttons = create_board_buttons(str(chat_id))

    await event.edit(f'It\'s {game["turn"]}\'s turn.\n{display_board(game["board"])}', buttons=buttons)