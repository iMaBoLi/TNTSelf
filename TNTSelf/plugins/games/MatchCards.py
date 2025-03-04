from TNTSelf import client
from telethon import events, Button
import uuid
import random
import asyncio

INFO = {
    "Category": "Games",
    "Name": "MatchingCards",
    "Info": {
        "Help": "To Create Matching Cards Game And Play With Friends!",
        "Commands": {
            "{CMD}GMatchingCards": {
                "Help": "To Play Matching Cards Game",
            },
        },
    },
}
client.functions.AddInfo(INFO)

STRINGS = {
    "start_game": "🎮 New Matching Cards Game Started!\n\n**{STR} Click The Button Below To Join To Game:",
    "already_registered": "❌ Game Is Full, Players Already Joined To Game!",
    "cant_play_against_self": "❌ You Cannot Play Against Yourself!",
    "game_started": "🎮 New Matching Cards Game Started!\n\n{STR} Players:\n\n{} : ( 🟦 )\n{} : ( 🟥 )\n\n{STR} Its** ( {} - {} ) Turn!",
    "game_not_found": "{STR} The Game Is Already Ended Or Not Found!",
    "not_your_turn": "❌ Its Not Your Turn!",
    "invalid_move": "❌ Invalid Move!",
    "win_message": "{STR} Game Is Ended!\n\n**🎉 Player** ( {} - {} ) Wins!",
    "draw_message": "{STR} Game Is Ended!\n\n**⚖️ Its A Draw!",
    "turn_message": "{STR} Next . . .\n\n{STR} Its** ( {} - {} ) Turn!",
}

ROWS = 4
COLS = 4
CARDS = ["🍎", "🍌", "🍇", "🍉", "🍊", "🍓", "🍒", "🥝", "🐶", "🐱", "🐭", "🐹", "🐰", "🐻", "🐼", "🦊"]
GAMES = {}

@client.Command(command="GMatchingCards")
async def start_matching_cards_game(event):
    await event.edit(client.STRINGS["wait"])
    res = await event.client.inline_query(client.bot.me.username, "MatchingCardsGAME")
    await res[0].click(event.chat_id)
    await event.delete()

@client.Inline(pattern="MatchingCardsGAME")
async def inline_matching_cards(event):
    game_id = str(uuid.uuid4())
    board = create_board()
    GAMES[game_id] = {
        "player1": event.sender_id,
        "player2": None,
        "board": board,
        "turn": None,
        "flipped": [],
        "pairs": {},
        "scores": {event.sender_id: 0},
    }
    text = client.getstrings(STRINGS)["start_game"]
    buttons = [[Button.inline("• Join Game •", f"JoinMatchingCards:{game_id}")]]
    await event.answer([event.builder.article("TNTSelf - Matching Cards Game 🎮", text=text, buttons=buttons)])

def create_board():
    selected_cards = random.sample(CARDS, ROWS * COLS // 2)
    pairs = selected_cards + selected_cards
    random.shuffle(pairs)
    return [[pairs[i * COLS + j] for j in range(COLS)] for i in range(ROWS)]

def create_board_buttons(game_id, game):
    buttons = []
    for i in range(ROWS):
        row_buttons = []
        for j in range(COLS):
            if (i, j) in game["pairs"]:
                row_buttons.append(Button.inline("✔️", "None"))
            elif (i, j) in game["flipped"]:
                row_buttons.append(Button.inline(game["board"][i][j], "None"))
            else:
                row_buttons.append(Button.inline("⬜", f"FlipMatchingCards:{game_id}:{i}:{j}"))
        buttons.append(row_buttons)
    return buttons

@client.Callback(data=r"JoinMatchingCards:(.*?)", onlysubs=False)
async def join_matching_cards_game(event):
    game_id = event.data.decode("utf-8").split(":")[1]
    user_id = event.sender_id
    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])
    if GAMES[game_id]["player2"] is None:
        if user_id == GAMES[game_id]["player1"]:
            return await event.answer(client.getstrings(STRINGS)["cant_play_against_self"], alert=True)
        await event.edit(client.STRINGS["wait"])
        GAMES[game_id]["player2"] = user_id
        GAMES[game_id]["scores"][user_id] = 0
        turn_player = random.choice([GAMES[game_id]["player1"], GAMES[game_id]["player2"]])
        GAMES[game_id]["turn"] = turn_player
        GAMES[game_id]["players"] = {
            GAMES[game_id]["player1"]: "🟦",
            GAMES[game_id]["player2"]: "🟥"
        }
        text = client.getstrings(STRINGS)["game_started"].format(
            GAMES[game_id]["player1"], GAMES[game_id]["player2"],
            turn_player, GAMES[game_id]["players"][turn_player]
        )
        buttons = create_board_buttons(game_id, GAMES[game_id])
        await event.edit(text=text, buttons=buttons)
    else:
        await event.answer(client.getstrings(STRINGS)["already_registered"])

@client.Callback(data=r"FlipMatchingCards:(.*?):(\d+):(\d+)", onlysubs=False)
async def flip_matching_cards(event):
    data = event.data.decode("utf-8").split(":")
    game_id, row, col = data[1], int(data[2]), int(data[3])
    
    if game_id not in GAMES:
        return await event.edit(client.getstrings(STRINGS)["game_not_found"])

    game = GAMES[game_id]
    player_id = event.sender_id

    if player_id != game["turn"]:
        return await event.answer(client.getstrings(STRINGS)["not_your_turn"], alert=True)
    
    if (row, col) in game["pairs"] or (row, col) in game["flipped"]:
        return await event.answer(client.getstrings(STRINGS)["invalid_move"], alert=True)

    game["flipped"].append((row, col))

    buttons = create_board_buttons(game_id, game)
    await event.edit(text=client.getstrings(STRINGS)["turn_message"].format(
        player_id, game["players"][game["turn"]]
    ), buttons=buttons)

    if len(game["flipped"]) == 2:
        await asyncio.sleep(2)

        first, second = game["flipped"]
        if game["board"][first[0]][first[1]] == game["board"][second[0]][second[1]]:
            game["pairs"][first] = True
            game["pairs"][second] = True
            game["scores"][player_id] += 1
        else:
            game["flipped"] = []
            game["turn"] = game["player2"] if game["turn"] == game["player1"] else game["player1"]

    try:
        buttons = create_board_buttons(game_id, game)
        await event.edit(text=client.getstrings(STRINGS)["turn_message"].format(
            player_id, game["players"][game["turn"]]
        ), buttons=buttons)
    except:
        pass

    if len(game["pairs"]) == ROWS * COLS:
        winner = max(game["scores"], key=game["scores"].get)
        text = client.getstrings(STRINGS)["win_message"].format(winner, game["players"][winner])
        await event.edit(text=text)
        del GAMES[game_id]